# MEMBER 4: User Interface, File Handling, and Project Integration
# Run with: streamlit run app.py

import json
from pathlib import Path
from datetime import date, timedelta

import streamlit as st
from weather_client import WeatherClient
from risk_analyzer import ActivityRiskAnalyzer
from recommendation_engine import RecommendationEngine, validate_location, validate_date

DATA_FILE = Path("saved_plans.json")


def load_saved_plans() -> list:
    try:
        if DATA_FILE.exists():
            with DATA_FILE.open("r", encoding="utf-8") as file:
                data = json.load(file)
                return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        st.warning("Saved plans could not be read. A fresh list will be used.")
    return []


def save_plan(plan: dict) -> None:
    plans = load_saved_plans()
    plans.append(plan)
    try:
        with DATA_FILE.open("w", encoding="utf-8") as file:
            json.dump(plans, file, indent=4, ensure_ascii=False)
    except OSError as exc:
        st.error(f"Could not save this plan: {exc}")


st.set_page_config(page_title="Weather Risk & Outdoor Activity Planner", page_icon="🌦️")
st.title("🌦️ Weather Risk & Outdoor Activity Planner")
st.write(
    "Check a forecast, estimate weather-related activity risks, "
    "and get practical advice before planning an outdoor activity."
)

location_input = st.text_input("Enter a city or town", placeholder="e.g. Abuja")
activity = st.selectbox("Choose an activity", ActivityRiskAnalyzer.ACTIVITIES)
# Open-Meteo's forecast API only covers today and roughly the next 16 days.
selected_date = st.date_input(
    "Forecast date",
    value=date.today(),
    min_value=date.today(),
    max_value=date.today() + timedelta(days=15),
)
run_button = st.button("Check Weather and Plan", type="primary")

# Streamlit reruns this whole script on every click. Results are kept in
# st.session_state so they stay on screen when the user ticks a packing item
# or presses "Save this plan".
if run_button:
    try:
        location = validate_location(location_input)
        date_text = validate_date(selected_date.isoformat())

        with st.spinner("Getting forecast and assessing risks..."):
            forecast = WeatherClient().get_forecast(location, date_text)
            risk_result = ActivityRiskAnalyzer().analyze(forecast, activity)
            recommendations = RecommendationEngine().recommend(forecast, risk_result)

        st.session_state["result"] = {
            "forecast": forecast,
            "risk_result": risk_result,
            "recommendations": recommendations,
        }
    except ValueError as exc:
        st.session_state.pop("result", None)
        st.error(str(exc))
    except Exception as exc:
        st.session_state.pop("result", None)
        st.error(
            "The weather service could not complete the request. "
            "Check your internet connection and try again."
        )
        st.caption(f"Technical detail: {exc}")

result = st.session_state.get("result")
if result:
    forecast = result["forecast"]
    risk_result = result["risk_result"]
    recommendations = result["recommendations"]

    st.subheader("Forecast")
    st.write(forecast.summary())
    st.metric("Maximum temperature", f"{forecast.temperature:.1f} °C")
    st.metric("Rain probability", f"{forecast.precipitation_probability}%")
    st.metric("Wind speed", f"{forecast.wind_speed:.1f} km/h")
    st.metric("UV index", f"{forecast.uv_index:.1f}")

    st.subheader("Activity Risk")
    st.write(f"**Activity:** {risk_result['activity']}")
    st.write(f"**Risk level:** {risk_result['risk']}")
    for reason in risk_result["reasons"]:
        st.write(f"- {reason}")
    st.info(risk_result["activity_note"])

    st.subheader("Recommendations")
    st.write(f"**Suggested timing:** {recommendations['best_time']}")
    for advice in recommendations["advice"]:
        st.write(f"- {advice}")

    st.subheader("Packing Checklist")
    for item in recommendations["packing_checklist"]:
        st.checkbox(item, key=f"pack_{item}")

    plan = {
        "location": forecast.location,
        "date": forecast.forecast_date,
        "activity": risk_result["activity"],
        "risk": risk_result["risk"],
        "temperature": forecast.temperature,
        "rain_probability": forecast.precipitation_probability,
        "wind_speed": forecast.wind_speed,
        "recommendations": recommendations,
    }
    if st.button("Save this plan"):
        save_plan(plan)
        st.success("Plan saved locally.")

st.divider()
st.subheader("Previously Saved Plans")
saved = load_saved_plans()
if saved:
    for index, plan in enumerate(reversed(saved), start=1):
        with st.expander(f"Plan {index}: {plan.get('location')} — {plan.get('date')}"):
            st.json(plan)
else:
    st.info("No saved plans yet. Run a forecast and save a plan to see it here.")

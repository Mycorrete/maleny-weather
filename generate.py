sudo tee /opt/weather-calendar/generate.py > /dev/null <<'PY'
#!/usr/bin/env python3

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

OUTPUT = Path("docs/maleny.ics")
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

params = urlencode({
    "latitude": -26.76001,
    "longitude": 152.84926,
    "daily": (
        "rain_sum,"
        "precipitation_probability_max,"
        "temperature_2m_max,"
        "temperature_2m_min"
    ),
    "timezone": "Australia/Brisbane",
    "forecast_days": 7,
})

url = "https://api.open-meteo.com/v1/forecast?" + params

with urlopen(url, timeout=30) as response:
    data = json.load(response)

daily = data["daily"]
generated = datetime.now(timezone.utc)
stamp = generated.strftime("%Y%m%dT%H%M%SZ")

lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Maleny Weather Calendar//Open-Meteo//EN",
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
    "X-WR-CALNAME:Maleny Weather",
    "X-WR-TIMEZONE:Australia/Brisbane",
    "REFRESH-INTERVAL;VALUE=DURATION:PT1H",
]

def escape(value):
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )

for index, date_string in enumerate(daily["time"]):
    day = date.fromisoformat(date_string)
    rain = daily["rain_sum"][index]
    chance = daily["precipitation_probability_max"][index]
    maximum = daily["temperature_2m_max"][index]
    minimum = daily["temperature_2m_min"][index]

    rain_text = "unknown" if rain is None else f"{rain:.1f}"
    chance_text = "unknown" if chance is None else f"{round(chance)}"
    max_text = "?" if maximum is None else f"{maximum:.0f}"
    min_text = "?" if minimum is None else f"{minimum:.0f}"

    summary = (
        f"Rain {rain_text} mm | {chance_text}% chance | "
        f"{max_text}/{min_text} C"
    )
    description = (
        f"Predicted rainfall: {rain_text} mm\n"
        f"Chance of precipitation: {chance_text}% "
        "(maximum probability across the day)\n"
        f"Temperature range: {min_text} to {max_text} C\n"
        "Forecast source: Open-Meteo\n"
        f"Generated: {stamp}"
    )

    lines.extend([
        "BEGIN:VEVENT",
        f"UID:maleny-{date_string}@weather-calendar.local",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{(day + timedelta(days=1)).strftime('%Y%m%d')}",
        "SUMMARY:" + escape(summary),
        "DESCRIPTION:" + escape(description),
        "TRANSP:TRANSPARENT",
        "END:VEVENT",
    ])

lines.append("END:VCALENDAR")

# ICS files formally use CRLF line endings.
content = "\r\n".join(lines) + "\r\n"
temporary = OUTPUT.with_suffix(".tmp")
temporary.write_bytes(content.encode("utf-8"))
temporary.replace(OUTPUT)
PY

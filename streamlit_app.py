"""MoveMatch Stockholm - find a job and a home together (Streamlit version)."""
import math

import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="MoveMatch Stockholm", page_icon="🏠", layout="wide")

JOBTECH_API = "https://jobsearch.api.jobtechdev.se/search"
STOCKHOLM_REGION = "CifL_Rzy_Mku"  # verify at https://taxonomy.api.jobtechdev.se
NET_FACTOR = 0.75  # rough net pay after tax

SAMPLE_JOBS = [
    ("Backend developer", "Northlight Tech", "Kista", "Tech", 59.403, 17.944),
    ("Data analyst", "Fjord Analytics", "Solna", "Tech", 59.360, 18.001),
    ("Product designer", "Brightpath", "Hammarby Sjöstad", "Tech", 59.304, 18.103),
    ("Registered nurse", "Södra Vård", "Södermalm", "Healthcare", 59.315, 18.071),
    ("Care assistant", "Hägersten Omsorg", "Hägersten", "Healthcare", 59.296, 17.962),
    ("Restaurant staff", "Kajen Kitchen", "Stockholm City", "Hospitality", 59.331, 18.059),
    ("Hotel receptionist", "Mälar Hotel", "Stockholm City", "Hospitality", 59.334, 18.063),
    ("Warehouse operator", "Nordfrakt", "Huddinge", "Logistics", 59.236, 17.982),
    ("Site worker", "Bygg Syd", "Nacka", "Construction", 59.310, 18.164),
]
HOMES = [
    ("1 room, Kista", "Kista", 59.403, 17.944, 9200, "second-hand"),
    ("1 room, Sundbyberg", "Sundbyberg", 59.361, 17.971, 10500, "first-hand"),
    ("Shared room, Södermalm", "Södermalm", 59.315, 18.071, 7500, "sublet"),
    ("2 rooms, Hammarby Sjöstad", "Hammarby Sjöstad", 59.304, 18.103, 15800, "second-hand"),
    ("1 room, Hägersten", "Hägersten", 59.296, 17.962, 8900, "sublet"),
    ("2 rooms, Huddinge", "Huddinge", 59.236, 17.982, 11200, "first-hand"),
    ("1 room, Solna", "Solna", 59.360, 18.001, 12900, "second-hand"),
    ("Studio, City", "Stockholm City", 59.331, 18.059, 14500, "sublet"),
    ("1 room, Nacka", "Nacka", 59.310, 18.164, 10800, "first-hand"),
]
CONTRACT_NOTE = {
    "first-hand": "Usually needs housing queue time.",
    "second-hand": "Time-limited. Needs landlord consent.",
    "sublet": "Short term. Higher scam risk, never pay before a viewing and signed contract.",
}
CHECKLIST = [
    ("6–8 weeks before", "Apply for jobs and ask for a written offer letter to show landlords."),
    ("4–6 weeks before", "Search sublets and second-hand homes. Pay only after a viewing and a signed contract."),
    ("Before you travel", "Check your right to work and residence permit status."),
    ("Arrival week", "Get a signed rental contract and register your address."),
    ("Arrival week", "Apply for a personnummer at Skatteverket."),
    ("After your personnummer", "Open a bank account and set up BankID."),
    ("First month", "Set up electricity, internet and an SL travel card."),
    ("First months", "Sign up for SFI Swedish classes."),
]


def distance_km(lat1, lon1, lat2, lon2):
    r = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def estimate_commute(lat1, lon1, lat2, lon2):
    """Rough minutes. Replace with real SL journey times via Trafiklab later."""
    return round(10 + distance_km(lat1, lon1, lat2, lon2) * 3.5)


def affordability(salary, rent):
    ratio = salary / rent
    if ratio >= 3:
        return "✅ Meets the 3× income rule"
    if ratio >= 2.5:
        return "⚠️ Borderline on income"
    return "❌ Likely too tight"


@st.cache_data(ttl=600, show_spinner=False)
def load_jobs(query):
    """Live jobs from JobTech, falling back to sample jobs."""
    try:
        r = requests.get(
            JOBTECH_API,
            params={"q": query, "region": STOCKHOLM_REGION, "limit": 25},
            headers={"accept": "application/json"},
            timeout=8,
        )
        r.raise_for_status()
        jobs = []
        for h in r.json().get("hits", []):
            coords = (h.get("workplace_address") or {}).get("coordinates")
            if not coords or coords[0] is None:
                continue
            jobs.append({
                "title": h.get("headline", "Job"),
                "employer": (h.get("employer") or {}).get("name", "Unknown employer"),
                "city": (h.get("workplace_address") or {}).get("municipality", ""),
                "sector": (h.get("occupation_group") or {}).get("label", ""),
                "lat": coords[1], "lon": coords[0],
                "url": h.get("webpage_url"),
            })
        return jobs, "live"
    except Exception:
        q = query.lower()
        jobs = [
            {"title": t, "employer": e, "city": c, "sector": s, "lat": la, "lon": lo, "url": None}
            for t, e, c, s, la, lo in SAMPLE_JOBS
            if not q or q in f"{t} {e} {s}".lower()
        ]
        return jobs, "sample"


st.title("🏠 MoveMatch Stockholm")
st.caption("Pick a job. See the homes you can actually get near it.")

with st.sidebar:
    st.header("Your search")
    query = st.text_input("Job search", placeholder="nurse, developer, chef")
    salary = st.number_input("Monthly gross pay (kr)", min_value=0, value=35000, step=500)
    max_minutes = st.select_slider("Longest commute (min)", options=[30, 45, 60], value=45)

tab_match, tab_list = st.tabs(["Match", "Arrival checklist"])

with tab_match:
    jobs, source = load_jobs(query)
    if source == "sample":
        st.info("Showing sample jobs. The live JobTech feed was not reachable.")
    if not jobs:
        st.warning("No jobs found. Try a broader search.")
    else:
        labels = [f"{j['title']} - {j['employer']}, {j['city']}" for j in jobs]
        job = jobs[labels.index(st.selectbox("Choose a job", labels))]
        if job["url"]:
            st.markdown(f"[Open the job ad]({job['url']})")

        rows = []
        for title, area, lat, lon, rent, contract in HOMES:
            mins = estimate_commute(job["lat"], job["lon"], lat, lon)
            if mins <= max_minutes:
                rows.append({
                    "title": title, "area": area, "lat": lat, "lon": lon, "rent": rent,
                    "contract": contract, "minutes": mins,
                    "ratio": salary / rent if salary else 0,
                })
        rows.sort(key=lambda r: (r["ratio"] < 3, r["minutes"]))

        if not rows:
            st.warning(f"No homes within {max_minutes} minutes. Allow a longer commute.")
        else:
            left, right = st.columns([3, 2])
            with left:
                st.subheader(f"Homes near {job['employer']}")
                for r in rows:
                    with st.container(border=True):
                        c1, c2 = st.columns([3, 1])
                        c1.markdown(f"**{r['title']}**")
                        c2.markdown(f"**{r['rent']:,} kr**".replace(",", " "))
                        share = round(r["rent"] / (salary * NET_FACTOR) * 100) if salary else None
                        extra = f" · {share}% of net pay" if share else ""
                        st.write(f"About {r['minutes']} min commute{extra}")
                        if salary:
                            st.write(affordability(salary, r["rent"]))
                        st.caption(f"{r['contract'].capitalize()}: {CONTRACT_NOTE[r['contract']]}")
            with right:
                st.subheader("Map")
                pts = [{"lat": job["lat"], "lon": job["lon"]}] + [
                    {"lat": r["lat"], "lon": r["lon"]} for r in rows
                ]
                st.map(pd.DataFrame(pts))
                st.caption("The first point is the workplace.")
        st.caption(
            "Commute times are estimates from distance. Net pay assumes about 25% tax. "
            "Housing listings are sample data until you connect a provider."
        )

with tab_list:
    st.subheader("Your move, in order")
    for i, (when, what) in enumerate(CHECKLIST):
        st.checkbox(f"**{when}**: {what}", key=f"step{i}")
    st.caption("Rules change. Confirm each step with Skatteverket and the Swedish Migration Agency.")

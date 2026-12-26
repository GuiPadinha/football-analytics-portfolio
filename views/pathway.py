"""Pathway: for players outside the data, anywhere in the world.

Every other page evaluates players already in open data. This page is for the
player who is not: build a dossier a foreign scout can trust (every field
labelled by evidence), and get told plainly which tier to aim at first --
including when England's GBE points say "not yet". Sentences are rule-generated
in src/pathway.py, same as the rest of the app.
"""

import json

import streamlit as st

from src.pathway import RED_FLAGS, dossier, sample_players
from views import components as ui

st.html('<div style="height:12px"></div>' + ui.page_header(
    "PATHWAY", "Outside the data? Become legible.",
    "A verified dossier and honest level matching for players no open dataset covers. "
    "Evidence is labelled per field; eligibility is stated plainly, not sold.",
))

for player in sample_players():
    data = dossier(player)
    st.subheader(f"{player.name} -- {player.country} (fictional example)")
    for line in data["summary"]:
        st.write(line)
    st.download_button(
        f"Download {player.name} dossier (JSON)",
        json.dumps(data, indent=2),
        file_name=f"{player.name.lower().replace(' ', '-')}-dossier.json",
        mime="application/json",
    )

st.subheader("Before you pay anyone anything")
for flag in RED_FLAGS:
    st.write("- " + flag)

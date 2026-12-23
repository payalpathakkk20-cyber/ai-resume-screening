
import base64
import hashlib
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px
from modules.resume_parser import (
    extract_experience_breakdown,
    extract_project_and_internship_sections,
    has_academic_score_in_range,
    parse_resume
)
from modules.scoring import matches_job_description, score_candidate
from category_classifier import classify_resume
from auth_store import (
    authenticate_user,
    create_account,
    initialize_user_store,
)

EXPERIENCE_PARSER_VERSION = 3


@st.dialog("Welcome to ASVORA")
def render_auth_dialog():
    st.caption("Sign in or create an account to upload resumes and get started.")
    sign_in_tab, create_account_tab = st.tabs(
        ["Sign in", "Create account"]
    )

    with sign_in_tab:
        with st.form("sign_in_form"):
            email = st.text_input("Email address", key="sign_in_email")
            password = st.text_input(
                "Password",
                type="password",
                key="sign_in_password",
            )
            submitted = st.form_submit_button(
                "Sign in",
                type="primary",
                width="stretch",
            )

        if submitted:
            user = authenticate_user(email, password)
            if user is None:
                st.error("The email or password is incorrect.")
            else:
                st.session_state["authenticated_user"] = user
                st.rerun()

    with create_account_tab:
        with st.form("create_account_form"):
            full_name = st.text_input("Full name", max_chars=100)
            email = st.text_input(
                "Email address",
                max_chars=254,
                key="create_account_email",
            )
            password = st.text_input(
                "Password (at least 8 characters)",
                type="password",
                key="create_account_password",
            )
            confirm_password = st.text_input(
                "Confirm password",
                type="password",
                key="confirm_account_password",
            )
            submitted = st.form_submit_button(
                "Create account",
                type="primary",
                width="stretch",
            )

        if submitted:
            if password != confirm_password:
                st.error("The passwords do not match.")
            else:
                try:
                    user = create_account(email, full_name, password)
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["authenticated_user"] = user
                    st.session_state["auth_notice"] = (
                        "Your account is ready. You are signed in."
                    )
                    st.rerun()


# --------------------------------
# Format experience in years/months
# --------------------------------

def format_experience(months):
    try:
        total_months = int(months)
    except (TypeError, ValueError):
        return "Not detected"

    if total_months <= 0:
        return "Not detected"

    years = total_months // 12
    remaining_months = total_months % 12

    parts = []

    if years:
        parts.append(
            f"{years} {'year' if years == 1 else 'years'}"
        )

    if remaining_months:
        parts.append(
            f"{remaining_months} {'month' if remaining_months == 1 else 'months'}"
        )

    return " ".join(parts)


def format_experience_by_type(
    internship_months,
    work_months,
    total_months,
    internship_is_minimum=False,
    work_is_minimum=False,
):
    formatted = []
    for months, label, is_minimum in (
        (internship_months, "Internship", internship_is_minimum),
        (work_months, "Work experience", work_is_minimum),
    ):
        try:
            months = int(months)
        except (TypeError, ValueError):
            months = 0
        if months > 0:
            if is_minimum and months % 12 == 0:
                years = months // 12
                duration = f"{years}+ {'year' if years == 1 else 'years'}"
            else:
                duration = format_experience(months)
                if is_minimum:
                    duration += "+"
            formatted.append(f"{duration} ({label})")

    if formatted:
        return "; ".join(formatted)
    return format_experience(total_months)


def format_academic_scores(scores):
    if not isinstance(scores, list) or not scores:
        return "Not detected"

    formatted = []
    for score in scores:
        value = f"{score['value']:g}"
        level = score.get("level")
        if score["kind"] == "percentage":
            level_label = {
                "bachelor": " (Bachelor's)",
                "hsc": " (HSC)",
                "ssc": " (SSC)",
                "postgraduate": " (Postgraduate)"
            }.get(level, "")
            formatted.append(f"{value}%{level_label}")
        elif level == "bachelor":
            formatted.append(f"{value} CGPA (Bachelor's)")
        elif level == "hsc":
            formatted.append(f"{value} CGPA (HSC)")
        elif level == "ssc":
            formatted.append(f"{value} CGPA (SSC)")
        elif level == "school":
            formatted.append(f"{value} CGPA (School)")
        elif level == "postgraduate":
            formatted.append(f"{value} CGPA (Postgraduate)")
        else:
            formatted.append(f"{value} CGPA")

    return ", ".join(formatted)


def style_blue_table(dataframe):
    styles = [
        {
            "selector": "thead th",
            "props": [
                ("background-color", "#14213d"),
                ("color", "#ffffff"),
                ("border-color", "#1e3a8a"),
                ("font-weight", "700")
            ]
        }
    ]

    def style_row(row):
        if row.name % 2 == 0:
            cell_style = (
                "background-color: #1e3a8a; "
                "color: #ffffff; border-color: #cbd7ea"
            )
        else:
            cell_style = (
                "background-color: #eaf2ff; "
                "color: #1e293b; border-color: #cbd7ea"
            )
        return [cell_style] * len(row)

    return (
        dataframe.reset_index(drop=True)
        .style
        .apply(style_row, axis=1)
        .set_table_styles(styles)
    )


@st.fragment
def render_recruiter_review(df):
    st.markdown(
        '<div id="recruiter-review-export" class="section-anchor"></div>',
        unsafe_allow_html=True
    )
    st.subheader("  Recruiter review & export")

    st.caption(
        "Shortlist decisions should be made by a human reviewer "
        "after checking the original resume."
    )
    st.caption(
        "Choose a candidate and decision below, or select a row in the "
        "table, then save to update the table and CSV."
    )

    review_df = df[
        [
            "file_name",
            "name",
            "email",
            "city",
            "experience_months",
            "internship_experience_months",
            "work_experience_months",
            "internship_experience_is_minimum",
            "work_experience_is_minimum",
            "primary_category",
            "match_score"
        ]
    ].copy()

    review_df["experience_months"] = review_df.apply(
        lambda candidate: format_experience_by_type(
            candidate["internship_experience_months"],
            candidate["work_experience_months"],
            candidate["experience_months"],
            candidate["internship_experience_is_minimum"],
            candidate["work_experience_is_minimum"],
        ),
        axis=1,
    )
    review_df.drop(
        columns=[
            "internship_experience_months",
            "work_experience_months",
            "internship_experience_is_minimum",
            "work_experience_is_minimum",
        ],
        inplace=True,
    )

    review_df.rename(
        columns={
            "city": "Place",
            "experience_months": "Experience"
        },
        inplace=True
    )

    candidate_key_counts = {}
    candidate_keys = []
    for values in review_df[
        ["file_name", "email", "name"]
    ].itertuples(index=False, name=None):
        base_key = tuple(
            "" if pd.isna(value) else str(value)
            for value in values
        )
        occurrence = candidate_key_counts.get(base_key, 0)
        candidate_key_counts[base_key] = occurrence + 1
        candidate_keys.append((*base_key, occurrence))

    candidate_labels = {
        key: (
            f"{key[2] or 'Unnamed candidate'} - {key[0]}"
            + (f" ({key[3] + 1})" if key[3] else "")
        )
        for key in candidate_keys
    }

    if "recruiter_decisions" not in st.session_state:
        st.session_state["recruiter_decisions"] = {}
    decisions = st.session_state["recruiter_decisions"]
    review_df["decision"] = [
        decisions.get(key, "Needs review")
        for key in candidate_keys
    ]

    candidate_column, decision_column, save_column = st.columns(
        [2, 1.2, 1],
        vertical_alignment="bottom"
    )
    selected_candidate = candidate_column.selectbox(
        "Candidate to update",
        candidate_keys,
        format_func=lambda key: candidate_labels[key],
        key="recruiter_review_candidate"
    )
    decision_options = [
        "Needs review",
        "Shortlist",
        "Hold",
        "Reject"
    ]
    current_decision = decisions.get(
        selected_candidate,
        "Needs review"
    )
    decision_widget_key = (
        f"recruiter_review_decision_{selected_candidate!r}"
    )
    selected_decision = decision_column.selectbox(
        "Recruiter decision",
        decision_options,
        index=decision_options.index(current_decision),
        key=decision_widget_key
    )
    if save_column.button(
        "Save decision",
        type="primary",
        width="content"
    ):
        updated_decisions = dict(decisions)
        updated_decisions[selected_candidate] = selected_decision
        st.session_state["recruiter_decisions"] = updated_decisions
        selected_position = candidate_keys.index(selected_candidate)
        review_df.iloc[
            selected_position,
            review_df.columns.get_loc("decision")
        ] = selected_decision

    review_display = review_df.copy()
    review_display["match_score"] = review_display["match_score"].map(
        lambda score: f"{score:.1f}%"
    )

    def select_candidate_from_table():
        selection = st.session_state[
            "recruiter_review_table"
        ].selection
        if selection.cells:
            st.session_state["recruiter_review_candidate"] = (
                candidate_keys[selection.cells[0][0]]
            )

    st.dataframe(
        style_blue_table(
            review_display.rename(
                columns={
                    "decision": "Recruiter decision",
                    "match_score": "Match score"
                }
            )
        ),
        width="stretch",
        hide_index=True,
        on_select=select_candidate_from_table,
        selection_mode="single-cell",
        key="recruiter_review_table"
    )

    csv = review_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇️ Download screening results (CSV)",
        csv,
        "candidate_screening_results.csv",
        "text/csv"
    )

    shortlisted_names = review_df.loc[
        review_df["decision"] == "Shortlist",
        "file_name"
    ].tolist()

    st.metric(
        "Recruiter-shortlisted candidates",
        len(shortlisted_names)
    )


# --------------------------------
# Page configuration
# --------------------------------

st.set_page_config(
    page_title="ASVORA | Resume Intelligence",
    page_icon="asvora.jpeg",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
:root {
    --navy: #14213d;
    --blue: #3559c7;
    --teal: #0f9388;
    --ink: #1e293b;
    --muted: #64748b;
    --line: #dfe6f0;
    --surface: #ffffff;
    --canvas: #f4f7fc;
}

.stApp {
    background: linear-gradient(180deg, #f8faff 0%, var(--canvas) 24rem);
    color: var(--ink);
    color-scheme: light;
    --text-color: var(--ink);
    --secondary-text-color: var(--muted);
    --background-color: var(--canvas);
    --secondary-background-color: #edf2fa;
    font-family: 'Segoe UI', Arial, sans-serif;
}

[data-testid="stAlert"] {
    background: #edf2fa !important;
    border: 1px solid #d9e2f0 !important;
    color: var(--ink) !important;
}
[data-testid="stAlert"] * {
    background: transparent !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}
[data-testid="stExpander"] details > summary {
    background: var(--canvas) !important;
    color: var(--ink) !important;
}
[data-testid="stExpander"] details > summary * {
    background: transparent !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}

[data-testid="stSidebar"] { color: var(--ink); }
[data-testid="stWidgetLabel"], [data-testid="stMarkdownContainer"] {
    color: var(--ink) !important;
}
[data-testid="stCaptionContainer"] { color: var(--ink) !important; }
input, textarea, [role="combobox"] { color: var(--ink) !important; }
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [role="combobox"] {
    background-color: var(--surface) !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    caret-color: var(--ink);
}
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stTextArea"] textarea {
    background-color: var(--surface) !important;
    color: var(--ink) !important;
    border-color: #b9c5e3 !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stSelectbox"] [role="combobox"] {
    background: var(--surface) !important;
    border-color: #b9c5e3 !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stSelectbox"] [role="combobox"] * {
    background: transparent !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"] svg,
[data-testid="stSelectbox"] [data-baseweb="select"] svg path {
    fill: var(--navy) !important;
    stroke: var(--navy) !important;
}
[data-testid="stDownloadButton"] button {
    background: var(--surface) !important;
    border: 1px solid #b9c5e3 !important;
    color: var(--ink) !important;
}
[data-testid="stDownloadButton"] button * {
    background: transparent !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}
input::placeholder, textarea::placeholder {
    color: var(--muted) !important;
    opacity: 1;
}
[data-testid="stText"],
[data-testid="stText"] * {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}
[data-testid="stText"] {
    background: var(--canvas) !important;
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: .8rem 1rem;
}
[data-testid="stText"] pre {
    background: transparent !important;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
[data-testid="stExpander"] [data-testid="stCaptionContainer"],
[data-testid="stExpander"] [data-testid="stCaptionContainer"] * {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}
[data-testid="stNumberInput"] button {
    background-color: var(--surface) !important;
    color: var(--ink) !important;
}

[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"] {
    display: none !important;
}
[data-testid="stSidebar"] {
    background: #fff;
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.4rem; }
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: var(--navy);
    font-family: 'Segoe UI', Arial, sans-serif;
}

.block-container {
    max-width: 1380px;
    padding-top: .5rem;
    padding-bottom: 3rem;
    padding-left: clamp(1.5rem, 2.2vw, 2.4rem);
    padding-right: clamp(1rem, 1.8vw, 2rem);
}

h1, h2, h3 {
    color: var(--navy);
    font-family: 'Segoe UI', Arial, sans-serif;
    letter-spacing: -.035em;
}
h1 {
    font-size: clamp(2rem, 3.2vw, 2.7rem) !important;
    font-weight: 750 !important;
    line-height: 1.12 !important;
}
h2 { font-size: 1.5rem !important; font-weight: 700 !important; }
h3 { font-size: 1.12rem !important; font-weight: 700 !important; }

.screening-banner-frame {
    display: block;
    width: 100%;
    max-width: 1380px;
    margin: 0 auto .75rem;
    overflow: hidden;
    border-radius: 14px;
    box-shadow: 0 12px 32px rgba(20, 33, 61, .07);
}
.screening-banner {
    display: block;
    width: 100%;
    height: auto;
    clip-path: inset(1.5% .6% round 12px);
    opacity: .96;
}
.onboarding-card {
    min-height: 165px;
    padding: 1.25rem;
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 16px;
    box-shadow: 0 6px 20px rgba(20, 33, 61, .045);
}
.onboarding-number {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 2rem;
    height: 2rem;
    margin-bottom: .8rem;
    background: #edf2ff;
    border-radius: 10px;
    color: var(--blue);
    font-size: .85rem;
    font-weight: 750;
}
.onboarding-card h3 {
    margin: 0 0 .45rem;
    font-size: 1.05rem !important;
}
.onboarding-card p {
    margin: 0;
    color: var(--muted);
    font-size: .92rem;
    line-height: 1.55;
}

[data-testid="stMetric"] {
    padding: 1.2rem 1.25rem;
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: 16px;
    box-shadow: 0 6px 20px rgba(20, 33, 61, .045);
    transition: transform .18s ease, box-shadow .18s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(20, 33, 61, .09);
}
[data-testid="stMetricLabel"] {
    color: var(--muted);
    font-size: .82rem;
    font-weight: 650;
}
[data-testid="stMetricValue"] {
    color: var(--navy);
    font-family: 'Segoe UI', Arial, sans-serif;
    font-weight: 700;
}
[data-testid="stDataFrame"], [data-testid="stDataEditor"] {
    border: 1px solid var(--line);
    border-radius: 14px;
    overflow: hidden;
}
[data-testid="stFileUploader"] {
    padding: .7rem;
    background: #fff;
    border: 1px dashed #b9c5e3;
    border-radius: 16px;
}
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    border-radius: 10px;
    font-weight: 700;
}
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primary"],
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primaryFormSubmit"],
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primary"],
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primaryFormSubmit"] {
    width: fit-content;
    min-width: 9rem;
    min-height: 2.5rem;
    background: linear-gradient(135deg, var(--navy), #274b9f) !important;
    border: 1px solid var(--navy) !important;
    box-shadow: 0 6px 16px rgba(20, 33, 61, .3) !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 750;
    transition: transform .18s ease, box-shadow .18s ease,
        background .18s ease;
}
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primary"] *,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primaryFormSubmit"] *,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primary"] *,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primaryFormSubmit"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primary"]:hover,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primary"]:hover,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primaryFormSubmit"]:hover {
    background: linear-gradient(135deg, var(--blue), #2148b3) !important;
    border-color: var(--blue) !important;
    box-shadow: 0 9px 20px rgba(53, 89, 199, .38) !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    transform: translateY(-1px);
}
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primary"]:focus-visible,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[data-testid="stBaseButton-primaryFormSubmit"]:focus-visible,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primary"]:focus-visible,
:is([data-testid="stButton"], [data-testid="stFormSubmitButton"]) > button[kind="primaryFormSubmit"]:focus-visible {
    outline: 3px solid rgba(53, 89, 199, .35);
    outline-offset: 2px;
}
.section-nav-shell {
    box-sizing: border-box;
    width: 100%;
    max-width: 1380px;
    margin: 0 auto .75rem;
    display: flex;
    align-items: center;
    gap: 1.25rem;
}
.section-nav {
    box-sizing: border-box;
    display: flex;
    align-items: center;
    flex: 1 1 auto;
    min-width: 0;
    flex-wrap: nowrap;
    overflow-x: auto;
    overflow-y: hidden;
    scrollbar-width: thin;
    justify-content: flex-start;
    gap: .55rem;
    margin: 0;
    padding: .7rem .85rem;
    background: #ffffff;
    border: 1px solid #cbd7ea;
    border-top: 3px solid #3559c7;
    border-radius: 14px;
    box-shadow: 0 8px 22px rgba(20, 33, 61, .14);
}
@media (min-width: 701px) and (max-width: 1320px) {
    body:has([data-testid="stSidebar"][data-collapsed="false"]) .section-nav-label {
        display: none;
    }
}
.section-nav-label {
    flex: 0 0 auto;
    margin-right: .25rem;
    color: #64748b;
    font-size: .75rem;
    font-weight: 750;
    letter-spacing: .06em;
    text-transform: uppercase;
}
.section-nav-logo {
    box-sizing: border-box;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: 0 0 14rem;
    align-self: stretch;
    overflow: hidden;
}
.section-nav-logo img {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: contain;
}
.section-nav a {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: 1 0 auto;
    min-height: 2.2rem;
    padding: .4rem .7rem;
    background: var(--blue);
    border: 1px solid var(--blue);
    border-radius: 9px;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: .82rem;
    font-weight: 650;
    text-decoration: none !important;
    text-align: center;
    white-space: nowrap;
    cursor: pointer;
    transition: background .18s ease, border-color .18s ease, color .18s ease;
}
.section-nav a:hover {
    background: var(--navy);
    border-color: var(--navy);
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
.section-nav a:focus-visible {
    outline: 3px solid #3559c7;
    outline-offset: 2px;
}
.section-anchor {
    scroll-margin-top: 4rem;
}
[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid var(--line);
    box-shadow: 4px 0 18px rgba(20, 33, 61, .035);
}
[data-testid="stSidebar"] > div:first-child {
    padding: 1.25rem 1rem 2rem;
}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
    color: var(--navy) !important;
    font-size: .86rem;
    font-weight: 650;
}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input {
    border-radius: 10px !important;
    padding: .65rem .8rem !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus {
    border-color: var(--blue) !important;
    box-shadow: 0 0 0 3px rgba(53, 89, 199, .14) !important;
}
[data-testid="stFileUploader"] section {
    background: #f7f9ff !important;
    border: 1px dashed #a9b8da !important;
    border-radius: 14px !important;
    color: var(--ink) !important;
    transition: background .18s ease, border-color .18s ease;
}
[data-testid="stFileUploader"] section:hover {
    background: #f0f4ff !important;
    border-color: var(--blue) !important;
}
[data-testid="stFileUploader"] section button {
    background: var(--blue) !important;
    border: 0 !important;
    border-radius: 9px !important;
    color: #ffffff !important;
    font-weight: 700 !important;
}
[data-testid="stFileUploader"] section button * {
    background: transparent !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
[data-testid="stFileUploader"] section p,
[data-testid="stFileUploader"] section span {
    color: var(--ink) !important;
}
[data-testid="stExpander"] {
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 14px;
    overflow: hidden;
}
[data-testid="stExpander"] details > summary {
    font-weight: 650;
    padding: .55rem .9rem;
}
[data-testid="stAlert"] {
    border-radius: 14px !important;
    box-shadow: 0 4px 14px rgba(20, 33, 61, .04);
    padding: .9rem 1rem !important;
}
[data-testid="stDataFrame"], [data-testid="stDataEditor"] {
    border-radius: 14px;
    box-shadow: 0 5px 18px rgba(20, 33, 61, .04);
}
.stButton > button, .stDownloadButton > button {
    background: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    color: var(--navy) !important;
    padding: .55rem .95rem !important;
    transition: background .18s ease, border-color .18s ease, transform .18s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background: #eff4ff !important;
    border-color: var(--blue) !important;
    color: var(--navy) !important;
    transform: translateY(-1px);
}
.stButton > button *, .stDownloadButton > button * {
    color: var(--navy) !important;
    -webkit-text-fill-color: var(--navy) !important;
}
.stApp h3 {
    margin-top: 1.65rem;
    margin-bottom: .45rem;
}
.site-footer {
    box-sizing: border-box;
    width: min(calc(100% - 2rem), 1380px);
    margin: 2rem auto 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: .8rem 1rem;
    background: rgba(255, 255, 255, .97);
    border: 1px solid #cbd7ea;
    border-top: 4px solid var(--blue);
    border-radius: 16px;
    box-shadow: 0 10px 28px rgba(20, 33, 61, .16);
    backdrop-filter: blur(14px);
}
.footer-brand {
    display: flex;
    align-items: center;
    gap: .7rem;
    min-width: 0;
}
.footer-logo {
    display: block;
    width: 74px;
    max-height: 40px;
    object-fit: contain;
    border-right: 1px solid var(--line);
    padding-right: .6rem;
}
.footer-copy {
    display: flex;
    flex-direction: column;
    gap: .25rem;
}
.footer-name {
    color: var(--navy);
    font-size: .82rem;
    font-weight: 750;
    line-height: 1.35;
}
.footer-name-short { display: none; }
.footer-tagline {
    color: var(--muted);
    font-size: .7rem;
}
.footer-links {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    flex-wrap: wrap;
    gap: .4rem;
}
.footer-links a {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 2.5rem;
    height: 2.5rem;
    padding: 0;
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 10px;
    color: var(--navy) !important;
    text-decoration: none !important;
    transition: background .18s ease, border-color .18s ease, transform .18s ease;
}
.footer-links a:hover {
    background: #edf3ff;
    border-color: #c4d2ec;
    color: var(--navy) !important;
    transform: translateY(-1px);
}
.footer-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 1.35rem;
    height: 1.35rem;
    color: var(--blue);
}
.footer-icon-linkedin {
    background: #0a66c2;
    border-radius: 3px;
    color: #ffffff;
    -webkit-text-fill-color: #ffffff;
    font-size: .78rem;
    font-weight: 800;
    letter-spacing: -.06em;
}
.footer-icon-website {
    background: #e8f3ff;
    border-radius: 50%;
    color: #0866c2;
}
.footer-icon-instagram {
    background: linear-gradient(
        45deg,
        #feda75 0%,
        #fa7e1e 25%,
        #d62976 55%,
        #962fbf 75%,
        #4f5bd5 100%
    );
    border-radius: .38rem;
    color: #ffffff;
}
.footer-icon-instagram svg { stroke: #ffffff; }
.footer-icon svg {
    display: block;
    width: 1.1rem;
    height: 1.1rem;
    fill: none;
    stroke: currentColor;
    stroke-linecap: round;
    stroke-linejoin: round;
    stroke-width: 1.8;
}
.footer-credit {
    margin: .75rem 0 0;
    color: var(--muted);
    font-size: .75rem;
    text-align: center;
}
hr { border-color: var(--line); }

@media (max-width: 700px) {
    .section-nav-shell {
        width: 100%;
        gap: .6rem;
    }
    .section-nav {
        flex-wrap: nowrap;
        justify-content: flex-start;
        gap: .3rem;
        overflow-x: auto;
        overflow-y: hidden;
        padding: .45rem;
        scrollbar-width: thin;
    }
    .section-nav::-webkit-scrollbar { height: 4px; }
    .section-nav::-webkit-scrollbar-thumb {
        background: #9aabd0;
        border-radius: 999px;
    }
    .section-nav-label { display: none; }
    .section-nav-logo {
        flex-basis: 8.5rem;
    }
    .section-nav-logo img { min-width: 0; }
    .section-nav a {
        flex: 0 0 auto;
        padding: .34rem .5rem;
        font-size: .74rem;
    }
    .section-anchor { scroll-margin-top: 8rem; }
    .block-container { padding-bottom: 2rem; }
    .site-footer {
        align-items: center;
        flex-direction: row;
        flex-wrap: nowrap;
        gap: .3rem;
        padding: .45rem .55rem;
    }
    .footer-brand { align-items: center; flex: 1 1 auto; gap: .35rem; }
    .footer-logo { width: 38px; max-height: 28px; border-right: 0; padding-right: 0; }
    .footer-name { font-size: .68rem; }
    .footer-name-full, .footer-tagline { display: none; }
    .footer-name-short { display: inline; }
    .footer-links { justify-content: flex-end; flex: 0 0 auto; flex-wrap: nowrap; gap: .15rem; }
    .footer-links a { padding: 0; }
    .footer-icon { width: 1.2rem; height: 1.2rem; }
}
.st-key-account_header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 1000001;
    box-sizing: border-box;
    width: 100%;
    background: rgba(248, 250, 255, .98);
    padding: .1rem 0 .25rem;
    border-bottom: 1px solid var(--line);
    box-shadow: 0 4px 12px rgba(20, 33, 61, .06);
}
.st-key-account_header > [data-testid="stLayoutWrapper"] {
    max-width: 1380px;
    margin: 0 auto;
    padding-left: clamp(1.5rem, 2.2vw, 2.4rem);
    padding-right: clamp(1rem, 1.8vw, 2rem);
    box-sizing: border-box;
}
.st-key-account_header [data-testid="stColumn"]:last-child > [data-testid="stVerticalBlock"] {
    align-items: flex-end;
}
.account-header-spacer {
    height: 3rem;
}
.st-key-account_header h3 {
    margin: .1rem 0;
    font-size: 1.15rem !important;
    letter-spacing: -.02em;
}
.st-key-account_header [data-testid="stButton"] {
    display: flex;
    justify-content: flex-end;
}
@media (max-width: 700px) {
    .st-key-account_header [data-testid="stButton"] > button {
        min-width: 0;
        padding: .4rem .45rem;
        font-size: .75rem;
    }
    .st-key-account_header h3 {
        font-size: 1rem !important;
    }
}
</style>
""", unsafe_allow_html=True)

initialize_user_store()
authenticated_user = st.session_state.get("authenticated_user")

account_header = st.container(key="account_header")
with account_header:
    if authenticated_user is None:
        brand_column, action_column = st.columns(
            [4, 2],
            vertical_alignment="center",
        )
        with brand_column:
            st.markdown("### ASVORA | Resume Intelligence")
        with action_column:
            if st.button(
                "Sign in / Sign up",
                key="open_auth_dialog",
                type="primary",
                width="content",
            ):
                render_auth_dialog()
    else:
        brand_column, action_column = st.columns(
            [4, 2],
            vertical_alignment="center",
        )
        with brand_column:
            st.markdown("### ASVORA | Resume Intelligence")
        with action_column:
            user_column, signout_column = st.columns(
                [1.5, 1],
                vertical_alignment="center",
            )
            with user_column:
                st.caption(f"Signed in as **{authenticated_user['full_name']}**")
            with signout_column:
                if st.button(
                    "Sign out",
                    key="sign_out_button",
                    width="content",
                ):
                    for key in (
                        "authenticated_user",
                        "auth_notice",
                        "screening_result_cache",
                        "recruiter_decisions",
                        "resume_uploads",
                    ):
                        st.session_state.pop(key, None)
                    st.rerun()

st.markdown(
    '<div class="account-header-spacer" aria-hidden="true"></div>',
    unsafe_allow_html=True,
)

if authenticated_user is not None:
    auth_notice = st.session_state.pop("auth_notice", None)
    if auth_notice:
        st.success(auth_notice)

with st.container(key="section_navigation"):
    nav_logo = base64.b64encode(
        Path(__file__).with_name("asvora-nav.png").read_bytes()
    ).decode("ascii")
    screening_banner = base64.b64encode(
        Path(__file__).with_name("asvora-screening-banner.png").read_bytes()
    ).decode("ascii")
    st.markdown(f"""
    <div class="section-nav-shell">
        <span class="section-nav-logo" aria-label="ASVORA">
            <img src="data:image/png;base64,{nav_logo}" alt="ASVORA">
        </span>
        <nav class="section-nav" aria-label="Dashboard sections">
            <a href="#candidate-pipeline">Build your candidate pipeline</a>
            <a href="#candidate-screening-results">Screening results</a>
            <a href="#candidate-profile">Candidate profile</a>
            <a href="#talent-analytics">Talent analytics</a>
            <a href="#recruiter-review-export">Recruiter review &amp; export</a>
        </nav>
    </div>
    """, unsafe_allow_html=True)

st.markdown(f"""
<div class="screening-banner-frame">
    <img class="screening-banner" src="data:image/png;base64,{screening_banner}" alt="ASVORA resume screening banner">
</div>
""", unsafe_allow_html=True)


# Keep the existing default screening profile while the setup controls are hidden.
job_title = "Data Analyst"
job_description = (
    "We are looking for a Data Analyst with Python, SQL, Excel, Power BI, "
    "statistics and data visualization skills."
)
required_skills = [
    "Python", "SQL", "Excel", "Power BI", "Statistics",
    "Data Visualization", "Pandas", "NumPy", "Tableau"
]
role_text = "\n".join((job_title, job_description))
minimum_experience = 1.0


# --------------------------------
# Upload resumes
# --------------------------------

st.markdown(
    '<div id="candidate-pipeline" class="section-anchor"></div>',
    unsafe_allow_html=True
)
st.subheader(" Build your candidate pipeline")
if authenticated_user is None:
    st.caption("Create an account or sign in to upload resumes and compare role fit.")
    uploaded_files = None
    if st.button(
        "Sign in or create an account",
        key="pipeline_auth_button",
        type="primary",
    ):
        render_auth_dialog()
else:
    st.caption("Add PDF or DOCX resumes to extract candidate details and compare role fit.")
    uploaded_files = st.file_uploader(
        "Choose PDF or DOCX resumes",
        type=["pdf", "docx"],
        accept_multiple_files=True,
        key="resume_uploads",
    )

if not uploaded_files:
    st.session_state.pop("screening_result_cache", None)


# --------------------------------
# Resume processing
# --------------------------------

if uploaded_files:

    file_keys = [
        (
            uploaded.name,
            hashlib.sha256(uploaded.getvalue()).digest(),
            role_text,
            tuple(required_skills),
            minimum_experience,
            EXPERIENCE_PARSER_VERSION,
        )
        for uploaded in uploaded_files
    ]
    screening_cache = st.session_state.get(
        "screening_result_cache",
        {}
    )
    active_file_keys = set(file_keys)
    screening_cache = {
        key: value
        for key, value in screening_cache.items()
        if key in active_file_keys
    }
    files_to_process = [
        (uploaded, key)
        for uploaded, key in zip(uploaded_files, file_keys)
        if key not in screening_cache
    ]

    if files_to_process:
        progress = st.progress(0, text="Reading resumes...")

        for index, (uploaded, file_key) in enumerate(files_to_process):
            try:
                candidate = parse_resume(uploaded)
                candidate["file_name"] = uploaded.name

                resume_text = candidate.get("resume_text", "")
                category_result = classify_resume(resume_text)

                candidate["primary_category"] = (
                    category_result["primary_category"]
                )
                candidate["secondary_categories"] = (
                    category_result["secondary_categories"]
                )
                candidate["category_matched_skills"] = (
                    category_result["matched_skills"]
                )
                candidate["category_skills"] = (
                    category_result["category_skills"]
                )
                candidate["category_missing_skills"] = (
                    category_result["category_missing_skills"]
                )

                candidate.update(
                    score_candidate(
                        candidate,
                        required_skills=required_skills,
                        job_description=role_text,
                        minimum_experience=minimum_experience
                    )
                )
                screening_cache[file_key] = {
                    "candidate": candidate,
                    "error": None
                }
            except Exception as exc:
                screening_cache[file_key] = {
                    "candidate": None,
                    "error": f"{uploaded.name}: {exc}"
                }

            progress.progress(
                (index + 1) / len(files_to_process),
                text=f"Processed {index + 1}/{len(files_to_process)}"
            )

        progress.empty()

    st.session_state["screening_result_cache"] = screening_cache
    results = [
        screening_cache[key]["candidate"]
        for key in file_keys
        if screening_cache[key]["candidate"] is not None
    ]
    experience_fields = {
        "experience_months",
        "internship_experience_months",
        "work_experience_months",
        "internship_experience_is_minimum",
        "work_experience_is_minimum",
    }
    for candidate in results:
        if experience_fields.issubset(candidate):
            continue

        experience_breakdown = extract_experience_breakdown(
            candidate.get("resume_text", "")
        )
        candidate.update(experience_breakdown)
        candidate["experience_years"] = (
            experience_breakdown["experience_months"] / 12
        )
        candidate.update(
            score_candidate(
                candidate,
                required_skills=required_skills,
                job_description=role_text,
                minimum_experience=minimum_experience
            )
        )

    errors = [
        screening_cache[key]["error"]
        for key in file_keys
        if screening_cache[key]["error"] is not None
    ]
    if errors:

        st.warning(
            "Some files could not be processed:\n\n"
            + "\n".join(errors)
        )

    # --------------------------------
    # Display dashboard if results exist
    # --------------------------------

    if results:

        df = pd.DataFrame(results)
        df = df[
            df.apply(
                lambda candidate: matches_job_description(
                    candidate,
                    role_text,
                    required_skills
                ),
                axis=1
            )
        ].copy()

        if df.empty:
            st.info(
                "No uploaded resumes share text with this job description. "
                "Try adjusting the description or uploading relevant resumes."
            )
            st.stop()

        df = df.sort_values(
            "match_score",
            ascending=False
        ).reset_index(drop=True)

        df["review_status"] = "Needs review"

        # --------------------------------
        # 2. Screening overview
        # --------------------------------

        st.subheader(" Screening overview")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Resumes processed",
            len(results)
        )

        c2.metric(
            "Average match score",
            f"{df.match_score.mean():.1f}%"
        )

        c3.metric(
            "Candidates meeting experience",
            int(
                (df.experience_years >= minimum_experience).sum()
            )
        )

        c4.metric(
            "Top match",
            f"{df.match_score.max():.1f}%"
        )

        # --------------------------------
        # 3. Candidate filters
        # --------------------------------

        st.subheader("  Refine the pipeline")

        f1, f2, f3, f4, f5 = st.columns([1, 1, 1, 1, 1.4])

        min_score = f1.slider(
            "Minimum match score",
            0,
            100,
            0
        )

        skill_filter = f2.selectbox(
            "Filter by required skill",
            ["All"] + required_skills
        )

        category_filter = f3.selectbox(
            "Filter by IT Category",
            ["All"] + sorted(
                df["primary_category"].dropna().unique().tolist()
            )
        )

        city_values = df["city"].fillna("").astype(str).str.strip()
        city_options = sorted(
            city_values[city_values != ""].unique().tolist(),
            key=str.casefold
        )
        city_filter = f4.selectbox(
            "Filter by place",
            ["All"] + city_options
        )

        academic_filter_ranges = {
            "Percentage >60": ("percentage", 60, None, True, False),
            "Percentage 60-70": ("percentage", 60, 70, False, False),
            "Percentage 70-80": ("percentage", 70, 80, False, False),
            "Percentage 80-90": ("percentage", 80, 90, False, False),
            "Percentage 90-100": ("percentage", 90, 100, False, True),
            "BE/Bachelor's CGPA >6": ("cgpa", 6, None, True, False, "bachelor"),
            "BE/Bachelor's CGPA 6-7": ("cgpa", 6, 7, False, False, "bachelor"),
            "BE/Bachelor's CGPA 7-8": ("cgpa", 7, 8, False, False, "bachelor"),
            "BE/Bachelor's CGPA 8-9": ("cgpa", 8, 9, False, False, "bachelor"),
            "BE/Bachelor's CGPA 9-10": ("cgpa", 9, 10, False, True, "bachelor"),
        }
        academic_filter = f5.selectbox(
            "Filter by percentage / CGPA",
            ["All"] + list(academic_filter_ranges)
        )
        st.caption(
            "Percentage and 10-point CGPA use separate ranges. "
            "BE/Bachelor CGPA filters include only scores identified as "
            "bachelor's degree CGPAs. HSC and SSC results are labeled separately."
        )

        filtered = df[
            df.match_score >= min_score
        ].copy()

        if category_filter != "All":

            filtered = filtered[
                filtered["primary_category"] == category_filter
            ]

        if city_filter != "All":
            filtered = filtered[
                filtered["city"].fillna("").str.casefold()
                == city_filter.casefold()
            ]

        if skill_filter != "All":

            filtered = filtered[
                filtered["skills"].apply(
                    lambda x: skill_filter.lower() in
                    [v.lower() for v in x]
                    if isinstance(x, list)
                    else False
                )
            ]

        if academic_filter != "All":
            filtered = filtered[
                filtered["academic_scores"].apply(
                    lambda scores: has_academic_score_in_range(
                        scores,
                        *academic_filter_ranges[academic_filter]
                    )
                )
            ]

        if filtered.empty:
            st.info(
                "No resumes match the selected filters. "
                "Try changing or clearing one or more filters."
            )
            st.stop()

        # --------------------------------
        # 3. Candidate table
        # --------------------------------

        st.markdown(
            '<div id="candidate-screening-results" class="section-anchor"></div>',
            unsafe_allow_html=True
        )
        st.subheader("Candidate screening results")
        st.caption(
            f"Showing {len(filtered)} of {len(df)} resumes matching the "
            "role details and configured skills "
            "after additional filters. Scores are decision-support signals, "
            "not hiring decisions. Select any cell in a row to view that "
            "candidate's profile."
        )

        display = filtered[
            [
                "file_name",
                "name",
                "email",
                "phone",
                "city",
                "primary_category",
                "academic_scores",
                "experience_months",
                "internship_experience_months",
                "work_experience_months",
                "internship_experience_is_minimum",
                "work_experience_is_minimum",
                "category_matched_skills",
                "category_missing_skills",
                "category_skills",
                "match_score"
            ]
        ].copy()

        display["experience_months"] = display.apply(
            lambda candidate: format_experience_by_type(
                candidate["internship_experience_months"],
                candidate["work_experience_months"],
                candidate["experience_months"],
                candidate["internship_experience_is_minimum"],
                candidate["work_experience_is_minimum"],
            ),
            axis=1,
        )
        display.drop(
            columns=[
                "internship_experience_months",
                "work_experience_months",
                "internship_experience_is_minimum",
                "work_experience_is_minimum",
            ],
            inplace=True,
        )
        display["city"] = display["city"].fillna("").apply(
            lambda city: city or "Not detected"
        )
        display["academic_scores"] = display[
            "academic_scores"
        ].apply(format_academic_scores)
        display["match_score"] = display["match_score"].map(
            lambda score: f"{score:.1f}%"
        )

        display["category_matched_skills"] = display.apply(
            lambda row: ", ".join(row["category_matched_skills"]) or "None detected"
            if row["category_skills"]
            else "No category skill profile",
            axis=1
        )
        display["category_missing_skills"] = display.apply(
            lambda row: ", ".join(row["category_missing_skills"]) or "None"
            if row["category_skills"]
            else "No category skill profile",
            axis=1
        )
        display.drop(columns=["category_skills"], inplace=True)

        display.rename(
            columns={
                "city": "Place",
                "experience_months": "Experience",
                "academic_scores": "Academic score",
                "category_matched_skills": "Category matched skills",
                "category_missing_skills": "Category missing skills",
                "match_score": "Match score"
            },
            inplace=True
        )

        def select_profile_from_table():
            selected_cells = st.session_state[
                "candidate_screening_table"
            ].selection.cells
            if selected_cells:
                selected_position = selected_cells[0][0]
                if 0 <= selected_position < len(filtered):
                    st.session_state["candidate_profile_file"] = (
                        filtered["file_name"].iloc[selected_position]
                    )

        st.dataframe(
            style_blue_table(display),
            width="stretch",
            hide_index=True,
            on_select=select_profile_from_table,
            selection_mode="single-cell",
            key="candidate_screening_table"
        )

        # --------------------------------
        # 4. Candidate details
        # --------------------------------

        st.markdown(
            '<div id="candidate-profile" class="section-anchor"></div>',
            unsafe_allow_html=True
        )
        st.subheader(" Candidate profile")

        profile_candidates = filtered["file_name"].tolist()
        profile_selection_key = "candidate_profile_file"
        if st.session_state.get(profile_selection_key) not in profile_candidates:
            st.session_state[profile_selection_key] = profile_candidates[0]

        selected_file = st.selectbox(
            "Select a resume",
            profile_candidates,
            key=profile_selection_key,
        )

        person = next(
            x for x in results
            if x["file_name"] == selected_file
        )

        original_file = next(
            f for f in uploaded_files
            if f.name == selected_file
        )

        st.download_button(
            "⬇️ Download this original resume",
            original_file.getvalue(),
            file_name=selected_file
        )

        d1, d2, d3 = st.columns(3)

        d1.metric(
            "Match score",
            f'{person["match_score"]:.1f}%'
        )

        d2.metric(
            "Experience extracted",
            format_experience_by_type(
                person["internship_experience_months"],
                person["work_experience_months"],
                person["experience_months"],
                person["internship_experience_is_minimum"],
                person["work_experience_is_minimum"],
            )
        )

        d3.metric(
            "Category skills matched",
            f'{len(person["category_matched_skills"])} / {len(person["category_skills"])}'
            if person["category_skills"]
            else "N/A"
        )

        profile_left, profile_right = st.columns(2)
        with profile_left:
            st.markdown("#### Contact & background")
            st.write("**Name:**", person["name"] or "Not detected")
            st.write("**Email:**", person["email"] or "Not detected")
            st.write("**Phone:**", person["phone"] or "Not detected")
            st.write("**Place:**", person["city"] or "Not detected")
            st.write("**Primary IT category:**", person["primary_category"])
            st.write("**Other categories:**", ", ".join(person["secondary_categories"]) or "None detected")
            st.write("**Academic scores:**", format_academic_scores(person["academic_scores"]))
        with profile_right:
            st.markdown("#### Skills & evidence")
            if person["category_skills"]:
                st.write(
                    "**Category matched skills:**",
                    ", ".join(person["category_matched_skills"]) or "None detected"
                )
                st.write(
                    "**Category missing skills:**",
                    ", ".join(person["category_missing_skills"]) or "None"
                )
            else:
                st.write(
                    "**Category skill profile:**",
                    "No category skill profile is defined for this resume category."
                )
            st.write("**Education keywords:**", ", ".join(person["education"]) or "Not detected")
            st.write("**Role setup matched skills:**", ", ".join(person["matched_skills"]) or "None detected")
            st.write("**Role setup skills to verify:**", ", ".join(person["missing_skills"]) or "None")
            st.info(person["score_explanation"], icon="ℹ️")

        resume_sections = extract_project_and_internship_sections(
            person["resume_text"]
        )
        st.caption(
            "Project and internship details are extracted from the resume "
            "and shown as written. Verify them against the original file."
        )
        projects_column, internships_column = st.columns(2)
        with projects_column:
            st.markdown("#### Projects")
            if resume_sections["projects"]:
                for section in resume_sections["projects"]:
                    st.text(section)
            else:
                st.caption(
                    "No clearly labeled projects section was detected. "
                    "Check the original resume text below."
                )

        with internships_column:
            st.markdown("#### Internships")
            if resume_sections["internships"]:
                for section in resume_sections["internships"]:
                    st.text(section)
            else:
                st.caption(
                    "No clearly labeled internships section was detected. "
                    "Check the original resume text below."
                )

            for section in resume_sections["experience_with_internship"]:
                st.markdown(
                    "**Experience section containing an internship mention**"
                )
                st.text(section)

        with st.expander("Inspect extracted resume text"):
            st.caption("Always verify extracted details against the original resume.")
            st.text(person["resume_text"][:12000])

        # --------------------------------
        # 5. Overview charts
        # --------------------------------

        st.markdown(
            '<div id="talent-analytics" class="section-anchor"></div>',
            unsafe_allow_html=True
        )
        st.subheader(" Talent analytics")
        st.caption("Explore score distribution, strongest matches, and the mix of candidate profiles.")

        chart1, chart2 = st.columns(2)

        score_histogram = px.histogram(
                df,
                x="match_score",
                nbins=10,
                title="Match score distribution",
                color_discrete_sequence=["#3457d5"]
            )
        score_histogram.update_layout(
            template="plotly_white",
            margin=dict(l=12, r=12, t=55, b=12),
            xaxis_title="Match score",
            yaxis_title="Candidates",
            showlegend=False
        )
        chart1.plotly_chart(score_histogram, width="stretch")

        top_candidates = px.bar(
                df.head(10),
                x="match_score",
                y="name",
                orientation="h",
                title="Top candidates by match score",
                color="match_score",
                color_continuous_scale=["#b9c8fb", "#3457d5"],
                labels={"match_score": "Match score", "name": "Candidate"}
            )
        top_candidates.update_layout(
            template="plotly_white",
            margin=dict(l=12, r=12, t=55, b=12),
            yaxis={"categoryorder": "total ascending"},
            coloraxis_showscale=False
        )
        chart2.plotly_chart(top_candidates, width="stretch")

        # Candidates by IT category

        category_counts = df[
            "primary_category"
        ].value_counts()

        category_chart = px.bar(
            x=category_counts.values,
            y=category_counts.index,
            orientation="h",
            labels={"x": "Candidates", "y": "Primary IT category"},
            title="Candidate mix by primary IT category",
            color_discrete_sequence=["#24a89a"]
        )
        category_chart.update_layout(
            template="plotly_white",
            margin=dict(l=12, r=12, t=55, b=12),
            yaxis={"categoryorder": "total ascending"}
        )
        st.plotly_chart(category_chart, width="stretch")

        score_columns = ["skill_score", "experience_score", "semantic_score"]
        available_scores = [column for column in score_columns if column in df.columns]
        if available_scores:
            score_labels = {
                "skill_score": "Skills",
                "experience_score": "Experience",
                "semantic_score": "Role text similarity"
            }
            component_data = df[["name"] + available_scores].melt(
                id_vars="name",
                var_name="component",
                value_name="score"
            )
            component_data["component"] = component_data["component"].map(score_labels)
            component_chart = px.bar(
                component_data,
                x="name",
                y="score",
                color="component",
                barmode="group",
                title="Score components by candidate",
                labels={"name": "Candidate", "score": "Component score", "component": "Scoring evidence"},
                color_discrete_sequence=["#3457d5", "#24a89a", "#f0a64a"]
            )
            component_chart.update_layout(
                template="plotly_white",
                margin=dict(l=12, r=12, t=55, b=12),
                yaxis_range=[0, 100],
                legend_title_text=""
            )
            st.plotly_chart(component_chart, width="stretch")

        # --------------------------------
        # 6. Recruiter review and export
        # --------------------------------

        render_recruiter_review(df)

# --------------------------------
# No resumes uploaded
# --------------------------------

else:

    if authenticated_user is None:
        st.info("Your workspace is ready. Sign in or create an account to upload resumes and start screening.", icon="✨")
    else:
        st.info("Your workspace is ready. Add resumes above to start screening.", icon="✨")

    step1, step2, step3 = st.columns(3)
    with step1:
        st.markdown("""
        <div class="onboarding-card">
            <div class="onboarding-number">01</div>
            <h3>Define the role</h3>
            <p>Add a job title, description, required skills, and experience baseline in the sidebar.</p>
        </div>
        """, unsafe_allow_html=True)
    with step2:
        st.markdown("""
        <div class="onboarding-card">
            <div class="onboarding-number">02</div>
            <h3>Compare resumes</h3>
            <p>Upload PDF or DOCX files to extract candidate details and see explainable match evidence.</p>
        </div>
        """, unsafe_allow_html=True)
    with step3:
        st.markdown("""
        <div class="onboarding-card">
            <div class="onboarding-number">03</div>
            <h3>Review &amp; export</h3>
            <p>Verify original resumes, record recruiter decisions, and download the results as CSV.</p>
        </div>
        """, unsafe_allow_html=True)

footer_logo = base64.b64encode(
    Path(__file__).with_name("asvora.jpeg").read_bytes()
).decode("ascii")

st.markdown(f"""
<footer class="site-footer">
    <div class="footer-brand">
        <img
            class="footer-logo"
            src="data:image/jpeg;base64,{footer_logo}"
            alt="ASVORA IT Institute logo"
        >
        <div class="footer-copy">
            <span class="footer-name">
                <span class="footer-name-full">ASVORA IT Institute &amp; Professional Training</span>
                <span class="footer-name-short">ASVORA Institute</span>
            </span>
            <span class="footer-tagline">Learn · Build · Transform</span>
        </div>
    </div>
    <nav class="footer-links" aria-label="ASVORA links">
        <a
            href="https://www.linkedin.com/company/asvora-it-institute-professional-training/about/"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="ASVORA on LinkedIn"
        >
            <span class="footer-icon footer-icon-linkedin" aria-hidden="true">in</span>
        </a>
        <a
            href="https://www.asvoratech.com/"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="ASVORA website"
        >
            <span class="footer-icon footer-icon-website" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="9"></circle>
                    <ellipse cx="12" cy="12" rx="4" ry="9"></ellipse>
                    <path d="M3 12h18"></path>
                </svg>
            </span>
        </a>
        <a
            href="https://www.instagram.com/asvora_it_institute/"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="ASVORA on Instagram"
        >
            <span class="footer-icon footer-icon-instagram" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                    <rect x="3.5" y="3.5" width="17" height="17" rx="5"></rect>
                    <circle cx="12" cy="12" r="4"></circle>
                    <circle cx="17.5" cy="6.8" r=".8"></circle>
                </svg>
            </span>
        </a>
    </nav>
</footer>
<p class="footer-credit">© ASVORA IT Institute &amp; Professional Training. All rights reserved.</p>
""", unsafe_allow_html=True)

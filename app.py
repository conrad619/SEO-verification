import asyncio
import streamlit as st
import pandas as pd

from utm_checker import get_links_with_utm_issues
from heading_checker import check_headings
from image_checker import scan_images
from link_checker import check_links_in_page

st.set_page_config(
    page_title="Website Checker Dashboard",
    page_icon="🔎",
    layout="wide"
)

st.title("🔎 Website Checker Dashboard")
st.caption("Run UTM, heading, image, and link checks from one Python UI.")

url = st.text_input(
    "Page URL",
    placeholder="https://www.rakwireless.com/..."
)

checks = st.multiselect(
    "Choose checks to run",
    ["UTM / INT", "Headings", "Images", "Links"],
    default=["UTM / INT", "Headings", "Images", "Links"]
)

run = st.button("Run checks", type="primary")

if run:
    if not url:
        st.error("Please enter a URL.")
        st.stop()

    st.divider()

    if "UTM / INT" in checks:
        st.subheader("UTM / INT Check")

        with st.spinner("Checking UTM and INT parameters..."):
            utm_results = asyncio.run(get_links_with_utm_issues(url))

        if utm_results:
            st.warning(f"Found {len(utm_results)} UTM / INT issues.")
            st.dataframe(pd.DataFrame(utm_results), use_container_width=True)
        else:
            st.success("No UTM / INT issues found.")

    if "Images" in checks:
        st.subheader("Image Check")

        with st.spinner("Checking images..."):
            image_results = asyncio.run(scan_images(url))

        image_issues = []

        for img in image_results:
            if img["filename"].lower().endswith(".svg"):
                continue

            issues = []

            if not img["valid_name"]:
                issues.append("Invalid filename")

            if img["too_large"]:
                issues.append(f"Too large: {img['file_size_kb']} KB")

            if issues:
                image_issues.append({
                    "filename": img["filename"],
                    "alt": img["alt"] or "N/A",
                    "file_size_kb": img["file_size_kb"],
                    "issues": ", ".join(issues),
                    "src": img["src"]
                })

        if image_issues:
            st.warning(f"Found {len(image_issues)} image issues.")
            st.dataframe(pd.DataFrame(image_issues), use_container_width=True)
        else:
            st.success("No image issues found.")

    if "Headings" in checks:
        st.subheader("Heading Structure Check")

        with st.spinner("Checking headings..."):
            heading_results = asyncio.run(check_headings(url))

        headings = heading_results["headings"]
        issues = heading_results["issues"]

        if issues:
            st.warning("Heading issues found.")
            for issue in issues:
                st.write(f"- {issue}")
        else:
            st.success("No heading structure issues found.")

        if headings:
            st.dataframe(pd.DataFrame(headings), use_container_width=True)
        else:
            st.info("No headings found.")

    if "Links" in checks:
        st.subheader("Link Status Check")

        with st.spinner("Checking links..."):
            link_results = check_links_in_page(url)

        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("OK", len(link_results["ok"]))
        col2.metric("Redirects", len(link_results["redirect"]))
        col3.metric("404", len(link_results["not_found"]))
        col4.metric("Other", len(link_results["other"]))
        col5.metric("Errors", len(link_results["error"]))

        if link_results["redirect"]:
            st.markdown("### Redirects")
            st.dataframe(
                pd.DataFrame(link_results["redirect"], columns=["URL", "Status", "Location"]),
                use_container_width=True
            )

        if link_results["not_found"]:
            st.markdown("### 404 Not Found")
            st.dataframe(
                pd.DataFrame(link_results["not_found"], columns=["URL"]),
                use_container_width=True
            )

        if link_results["other"]:
            st.markdown("### Other Statuses")
            st.dataframe(
                pd.DataFrame(link_results["other"], columns=["URL", "Status"]),
                use_container_width=True
            )

        if link_results["error"]:
            st.markdown("### Errors")
            st.dataframe(
                pd.DataFrame(link_results["error"], columns=["URL", "Error"]),
                use_container_width=True
            )
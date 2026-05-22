import streamlit as st
import re
import pandas as pd
from io import BytesIO

st.set_page_config(layout="wide")

# =========================================================
# DARK MODE
# =========================================================
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

def toggle_dark():
    st.session_state.dark_mode = not st.session_state.dark_mode

col1, col2 = st.columns([9, 1])
with col1:
    st.title("🚀 DevOps Utility Suite")

with col2:
    if st.button("🌙" if not st.session_state.dark_mode else "☀️"):
        toggle_dark()

# =========================================================
# HELPERS
# =========================================================
def clean_lines(text):
    return [l.strip() for l in text.splitlines() if l.strip()]

def copy_box(label, content, key):
    st.code(content)
    st.download_button(f"📋 Copy {label}", content, f"{label}.txt", key=key)

# =========================================================
# SVG GENERATOR
# =========================================================
def svg_generator():
    st.header("🔐 SVG Generator")

    track = st.text_input("Track Name", key="svg_track")

    col1, col2 = st.columns(2)

    with col1:
        new_keys = st.text_area("New Keys", key="svg_new_keys")

    with col2:
        existing = st.text_area("Existing YAML", key="svg_existing")

    if st.button("Generate SVG", key="svg_btn"):

        keys = clean_lines(new_keys)
        existing_keys = set(re.findall(r'--from-literal=([^=]+)=', existing))

        final_keys, skipped = [], []

        for k in keys:
            clean = k.replace("_","-")
            if clean in existing_keys:
                skipped.append(clean)
            else:
                final_keys.append(clean)

        st.info(f"Total: {len(keys)} | New: {len(final_keys)} | Skipped: {len(skipped)}")

        if skipped:
            st.expander("Duplicates").code("\n".join(skipped))

        envs = ["DEV","SIT","PT","UAT","DEMO","PROD","DR"]

        # YAML OUTPUT
        st.subheader("YAML Output")
        yaml_all = ""

        for env in envs:
            yaml = " ".join(
                [f'--from-literal={k}="$({env}-{track}-{k})"' for k in final_keys]
            )
            st.markdown(f"**{env}**")
            copy_box(env, yaml, f"yaml_{env}")
            yaml_all += f"{env}:\n{yaml}\n\n"

        st.download_button("⬇ Download YAML", yaml_all, "yaml.txt", key="yaml_download")

        # AZURE + EXCEL
        st.subheader("Azure Key Vault List")

        rows = []

        for env in envs:
            lst = [f"{env}-{track}-{k}" for k in final_keys]
            st.markdown(f"**{env}**")
            copy_box(env, "\n".join(lst), f"azure_{env}")

            for item in lst:
                rows.append({"Environment": env, "Key": item})

        df = pd.DataFrame(rows)

        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="AzureKeys")

        buffer.seek(0)

        st.download_button(
            "⬇ Download Excel (.xlsx)",
            buffer,
            "azure_keys.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="excel_download"
        )


# =========================================================
# ✅ AKS GENERATOR (FIXED)
# =========================================================
def aks_generator():
    st.header("📦 AKS Generator")

    col1, col2 = st.columns(2)

    # ✅ LEFT → NEW KEYS
    with col1:
        new_raw = st.text_area(
            "New Keys (supports _ or -)",
            key="aks_new_keys"
        )

    # ✅ RIGHT → EXISTING YAML
    with col2:
        old_yaml = st.text_area(
            "Existing YAML",
            key="aks_existing_yaml"
        )

    if st.button("Generate AKS", key="aks_btn"):

        # =====================================================
        # ✅ Extract old YAML keys (from: key:)
        # =====================================================
        old_keys = set(re.findall(r"key:\s*([A-Za-z0-9\-_]+)", old_yaml))

        # =====================================================
        # ✅ Extract new keys + normalize
        # =====================================================
        lines = [l.strip() for l in new_raw.splitlines() if l.strip()]

        normalized_map = {}

        for line in lines:
            norm = line.replace("_", "-")
            normalized_map[norm] = line   # keep original form

        new_keys_set = set(normalized_map.keys())

        # =====================================================
        # ✅ Find unique keys
        # =====================================================
        unique_keys = new_keys_set - old_keys

        # =====================================================
        # ✅ METRICS
        # =====================================================
        st.metric("Old YAML Keys", len(old_keys))
        st.metric("New Keys Input", len(new_keys_set))
        st.metric("New Unique Keys", len(unique_keys))

        if not unique_keys:
            st.warning("No new keys found ✅")
            return

        # =====================================================
        # ✅ GENERATE OUTPUT (NO GAP)
        # =====================================================
        output = ""

        for i, key in enumerate(sorted(unique_keys)):
            env_name = key.replace('-', '_')   # ✅ name → underscore
            secret_key = key                  # ✅ key → hyphen

            block = (
                f"- name: {env_name}\n"
                f"  valueFrom:\n"
                f"    secretKeyRef:\n"
                f"      name: @@sys-SecretResourceName@@\n"
                f"      key: {secret_key}"
            )

            if i == 0:
                output = block
            else:
                output += "\n" + block

        st.code(output.strip())

        st.download_button(
            "📋 Copy AKS YAML",
            output,
            "aks_output.txt",
            key="aks_copy"
        )

# =========================================================
# ✅ VG GENERATOR
# =========================================================
def vg_generator():
    st.header("⚙️ VG Generator")

    col1, col2 = st.columns(2)

    # ✅ LEFT → VARIABLES
    with col1:
        new_vars = st.text_area("New Variables", key="vg_new_vars")

    # ✅ RIGHT → YAML
    with col2:
        existing_yaml = st.text_area("Existing YAML", key="vg_existing_yaml")

    if st.button("Generate VG", key="vg_btn"):

        new_vars_list = clean_lines(new_vars)

        existing_names = set()
        existing_values = set()

        name_pattern = re.compile(r'^\s*-\s*name\s*:\s*(.+)', re.MULTILINE)
        value_pattern = re.compile(r'value\s*:\s*(.+)')
        extract_pattern = re.compile(r'@@(.*?)@@')

        # ✅ Parse YAML
        for line in existing_yaml.splitlines():

            name_match = name_pattern.search(line)
            if name_match:
                existing_names.add(
                    name_match.group(1).strip().replace(" ", "").lower()
                )

            value_match = value_pattern.search(line)
            if value_match:
                extract = extract_pattern.search(value_match.group(1))
                if extract:
                    existing_values.add(
                        extract.group(1).strip().lower()
                    )

        unique, duplicates = [], []

        for var in new_vars_list:
            key = var.replace(" ", "").lower()

            if key in existing_names or key in existing_values:
                duplicates.append(var)
            else:
                unique.append(var)
                existing_names.add(key)
                existing_values.add(key)

        st.metric("Added", len(unique))
        st.metric("Skipped", len(duplicates))

        if duplicates:
            st.expander("Duplicates").code("\n".join(duplicates))

        # ✅ CLEAN OUTPUT (NO GAP)
        output = ""

        for i, v in enumerate(unique):
            block = f"- name: {v}\n  value: @@{v}@@"

            if i == 0:
                output = block
            else:
                output += "\n" + block

        st.code(output.strip())

        st.download_button(
            "📋 Copy VG YAML",
            output,
            "vg.txt",
            key="vg_copy"
        )

# =========================================================
# ✅ FORMATTER
# =========================================================
def quote_formatter():
    st.header("✨ Formatter")

    raw = st.text_area("Input List (one per line)", key="formatter_input")

    if st.button("Format", key="formatter_btn"):

        result = ",\n".join([f'"{x}"' for x in clean_lines(raw)])

        st.code(result)
        st.download_button("📋 Copy Output", result, "formatted.txt", key="formatter_copy")

# =========================================================
# MAIN
# =========================================================
tabs = st.tabs([
    "🔐 SVG",
    "📦 AKS",
    "⚙️ VG",
    "✨ Formatter"
])

with tabs[0]:
    svg_generator()

with tabs[1]:
    aks_generator()

with tabs[2]:
    vg_generator()

with tabs[3]:
    quote_formatter()
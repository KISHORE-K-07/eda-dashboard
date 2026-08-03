"""
Automated EDA Dashboard
=======================
A single-file Streamlit application for Exploratory Data Analysis.
Libraries: pandas, numpy, matplotlib, seaborn, streamlit, sqlite3
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import sqlite3
import io

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    
    page_title="Auto EDA Dashboard",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global style ─────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ---- palette ---- */
    :root {
        --bg:        #0f1117;
        --surface:   #1a1d27;
        --border:    #2e3147;
        --accent:    #7c6aff;
        --accent2:   #ff6b6b;
        --text:      #e2e4f0;
        --muted:     #8b90a8;
        --success:   #56d17e;
    }

    /* ---- global resets ---- */
    html, body, [class*="css"] {
        font-family: 'Inter', 'Segoe UI', sans-serif;
        color: var(--text);
    }

    /* ---- hero header ---- */
    .hero {
        background: linear-gradient(135deg, #1a1d27 0%, #12102a 100%);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 2.4rem 2.8rem 2rem;
        margin-bottom: 2rem;
    }
    .hero h1 {
        font-size: 2.2rem;
        font-weight: 800;
        letter-spacing: -0.04em;
        margin: 0 0 .4rem;
        background: linear-gradient(90deg, #a598ff 0%, #ff6b6b 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .hero p {
        color: var(--muted);
        font-size: .97rem;
        margin: 0;
    }

    /* ---- section headers ---- */
    .section-tag {
        display: inline-block;
        font-size: .68rem;
        font-weight: 700;
        letter-spacing: .14em;
        text-transform: uppercase;
        color: var(--accent);
        border: 1px solid var(--accent);
        border-radius: 4px;
        padding: 2px 8px;
        margin-bottom: .6rem;
    }
    .section-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--text);
        margin: 0 0 1rem;
    }

    /* ---- metric cards ---- */
    .metric-row {
        display: flex;
        gap: 1rem;
        margin-bottom: 1.4rem;
        flex-wrap: wrap;
    }
    .metric-card {
        flex: 1;
        min-width: 130px;
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.1rem 1.3rem;
    }
    .metric-card .val {
        font-size: 1.7rem;
        font-weight: 800;
        color: var(--accent);
        letter-spacing: -.03em;
    }
    .metric-card .lbl {
        font-size: .78rem;
        color: var(--muted);
        margin-top: 2px;
    }

    /* ---- info box ---- */
    .info-box {
        background: var(--surface);
        border: 1px solid var(--border);
        border-left: 3px solid var(--accent);
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 1rem;
        font-size: .9rem;
        color: var(--muted);
    }

    /* ---- missing data row ---- */
    .miss-row {
        display: flex;
        align-items: center;
        gap: .8rem;
        padding: .45rem 0;
        border-bottom: 1px solid var(--border);
    }
    .miss-col  { flex: 2; font-size: .88rem; }
    .miss-cnt  { flex: 1; font-size: .88rem; color: var(--accent2); font-weight: 600; }
    .miss-bar-wrap { flex: 3; background: var(--border); border-radius: 99px; height: 6px; }
    .miss-bar  { background: var(--accent2); border-radius: 99px; height: 6px; }

    /* ---- divider ---- */
    .divider { border: none; border-top: 1px solid var(--border); margin: 2rem 0; }

    /* ── sidebar refinements ── */
    section[data-testid="stSidebar"] {
        background: var(--surface);
        border-right: 1px solid var(--border);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Helpers ───────────────────────────────────────────────────────────────────

def set_plot_style():
    """Apply a dark, minimal matplotlib style consistent with the dashboard."""
    plt.rcParams.update({
        "figure.facecolor":  "#1a1d27",
        "axes.facecolor":    "#1a1d27",
        "axes.edgecolor":    "#2e3147",
        "axes.labelcolor":   "#8b90a8",
        "axes.titlecolor":   "#e2e4f0",
        "xtick.color":       "#8b90a8",
        "ytick.color":       "#8b90a8",
        "grid.color":        "#2e3147",
        "text.color":        "#e2e4f0",
        "figure.titlesize":  14,
        "axes.titlesize":    12,
        "axes.labelsize":    10,
        "xtick.labelsize":   9,
        "ytick.labelsize":   9,
    })

set_plot_style()


def render_section(tag: str, title: str):
    st.markdown(f'<span class="section-tag">{tag}</span>', unsafe_allow_html=True)
    st.markdown(f'<p class="section-title">{title}</p>', unsafe_allow_html=True)


def metric_cards(items: list[tuple]):
    """Render a row of metric cards. items = [(value, label), ...]"""
    cols_html = "".join(
        f'<div class="metric-card"><div class="val">{v}</div><div class="lbl">{l}</div></div>'
        for v, l in items
    )
    st.markdown(f'<div class="metric-row">{cols_html}</div>', unsafe_allow_html=True)


# ── 1 ▸ SIDEBAR — DATA INGESTION ──────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📂 Data Source")
    source_type = st.radio(
        "Choose input type",
        ["Upload file (CSV / JSON / XLSX)", "SQLite database (.db)"],
        index=0,
    )

df: pd.DataFrame | None = None
source_label = ""

# --- File upload branch ---
if source_type == "Upload file (CSV / JSON / XLSX)":
    with st.sidebar:
        uploaded_file = st.file_uploader(
            "Upload your dataset",
            type=["csv", "json", "xlsx"],
            help="Accepts .csv, .json, and .xlsx files.",
        )

    if uploaded_file is not None:
        ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        try:
            if ext == "csv":
                df = pd.read_csv(uploaded_file)
            elif ext == "json":
                df = pd.read_json(uploaded_file)
            elif ext == "xlsx":
                df = pd.read_excel(uploaded_file)
            source_label = uploaded_file.name
        except Exception as err:
            st.sidebar.error(f"❌ Could not read file: {err}")

# --- SQLite branch ---
else:
    with st.sidebar:
        db_file = st.file_uploader(
            "Upload SQLite database",
            type=["db"],
            help="Uploads a .db file and lets you pick a table.",
        )

    if db_file is not None:
        try:
            # Write to a temp bytes buffer so sqlite3 can open it
            db_bytes = db_file.read()
            tmp_path = "/tmp/uploaded_db.db"
            with open(tmp_path, "wb") as f:
                f.write(db_bytes)

            conn = sqlite3.connect(tmp_path)
            tables = pd.read_sql(
                "SELECT name FROM sqlite_master WHERE type='table'", conn
            )["name"].tolist()

            if not tables:
                st.sidebar.warning("No tables found in this database.")
            else:
                selected_table = st.sidebar.selectbox("Select table", tables)
                try:
                    df = pd.read_sql(f'SELECT * FROM "{selected_table}"', conn)
                    source_label = f"{db_file.name} › {selected_table}"
                except Exception as err:
                    st.sidebar.error(f"❌ Could not load table: {err}")
            conn.close()
        except Exception as err:
            st.sidebar.error(f"❌ Could not open database: {err}")

# ── Hero header ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="hero">
        <h1>Auto EDA Dashboard</h1>
        <p>Upload any dataset and get instant statistical summaries, missing-data
        analysis, and interactive visualisations — all in one place.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if df is None:
    st.markdown(
        '<div class="info-box">👆 Use the sidebar to upload a <strong>CSV, JSON, or XLSX</strong> file,'
        ' or connect to a <strong>SQLite .db</strong> to get started.</div>',
        unsafe_allow_html=True,
    )
    st.stop()

# ── Keep a clean copy for resets ─────────────────────────────────────────────
if "original_df" not in st.session_state or st.session_state.get("source") != source_label:
    st.session_state["original_df"] = df.copy()
    st.session_state["df"] = df.copy()
    st.session_state["source"] = source_label

df = st.session_state["df"]

# ──────────────────────────────────────────────────────────────────────────────
# 2 ▸ DATA PREPROCESSING & OVERVIEW
# ──────────────────────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
render_section("STEP 01", "Data Overview")

num_rows, num_cols = df.shape
num_numeric = df.select_dtypes(include=np.number).shape[1]
num_missing = int(df.isnull().sum().sum())

metric_cards([
    (f"{num_rows:,}", "Rows"),
    (f"{num_cols}", "Columns"),
    (f"{num_numeric}", "Numeric cols"),
    (f"{num_missing:,}", "Missing values"),
    (f"{source_label[:28]}…" if len(source_label) > 28 else source_label, "Source"),
])

# --- Raw data preview ---
with st.expander("📋 Raw Data Preview", expanded=True):
    n_preview = st.slider("Rows to display", 5, min(200, num_rows), 10, key="preview_n")
    st.dataframe(df.head(n_preview), use_container_width=True)

# --- Descriptive stats ---
with st.expander("📊 Descriptive Statistics (numeric columns)"):
    desc = df.describe().T
    desc.insert(0, "dtype", df.dtypes[desc.index].astype(str))
    st.dataframe(desc.style.format(precision=3), use_container_width=True)

# --- Data types ---
with st.expander("🗂️ Column Data Types"):
    dtype_df = pd.DataFrame({
        "Column": df.columns,
        "Dtype": df.dtypes.astype(str).values,
        "Non-null count": df.notnull().sum().values,
        "Null count": df.isnull().sum().values,
        "Unique values": df.nunique().values,
    })
    st.dataframe(dtype_df, use_container_width=True, hide_index=True)

# ── Missing data section ──────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
render_section("STEP 02", "Missing Data Analysis")

null_series = df.isnull().sum()
null_cols = null_series[null_series > 0].sort_values(ascending=False)

if null_cols.empty:
    st.success("✅ No missing values found — dataset is complete.")
else:
    st.markdown(
        f'<div class="info-box">Found <strong>{len(null_cols)}</strong> column(s) with missing values'
        f' (<strong>{num_missing:,}</strong> cells total).</div>',
        unsafe_allow_html=True,
    )

    # Visual bar representation
    html_rows = ""
    for col, cnt in null_cols.items():
        pct = cnt / num_rows * 100
        html_rows += (
            f'<div class="miss-row">'
            f'<span class="miss-col">{col}</span>'
            f'<span class="miss-cnt">{cnt} ({pct:.1f}%)</span>'
            f'<div class="miss-bar-wrap"><div class="miss-bar" style="width:{pct:.1f}%"></div></div>'
            f'</div>'
        )
    st.markdown(html_rows, unsafe_allow_html=True)

    st.markdown("#### Handle missing values")
    col_a, col_b, col_c = st.columns([1, 1, 1])

    with col_a:
        if st.button("🗑️ Drop rows with NaN", use_container_width=True):
            st.session_state["df"] = st.session_state["df"].dropna()
            st.success(f"Dropped rows. New shape: {st.session_state['df'].shape}")
            st.rerun()

    with col_b:
        fill_val = st.text_input("Fill value (numeric cols)", value="0", key="fill_input")
        if st.button("🔧 Fill numeric NaN", use_container_width=True):
            try:
                v = float(fill_val)
                num_cols_list = st.session_state["df"].select_dtypes(include=np.number).columns
                st.session_state["df"][num_cols_list] = st.session_state["df"][num_cols_list].fillna(v)
                st.success(f"Filled numeric NaN with {v}.")
                st.rerun()
            except ValueError:
                st.error("Enter a valid number.")

    with col_c:
        if st.button("↩️ Reset to original", use_container_width=True):
            st.session_state["df"] = st.session_state["original_df"].copy()
            st.success("Dataset reset to original.")
            st.rerun()

    df = st.session_state["df"]

# ──────────────────────────────────────────────────────────────────────────────
# 3 ▸ INTERACTIVE VISUALIZATION ENGINE
# ──────────────────────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
render_section("STEP 03", "Interactive Visualisation Engine")

numeric_cols   = df.select_dtypes(include=np.number).columns.tolist()
categoric_cols = df.select_dtypes(exclude=np.number).columns.tolist()

ACCENT_PALETTE = ["#7c6aff", "#ff6b6b", "#56d17e", "#ffb347", "#4fc3f7", "#f48fb1"]

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_bar, tab_hist, tab_heat, tab_scatter, tab_box = st.tabs([
    "📊 Bar Chart",
    "📈 Histogram",
    "🌡️ Correlation Heatmap",
    "🔵 Scatter Plot",
    "📦 Box Plot",
])

# ── TAB 1 — Bar Chart ─────────────────────────────────────────────────────────
with tab_bar:
    if not categoric_cols:
        st.info("No categorical columns detected in this dataset.")
    else:
        c1, c2, c3 = st.columns([2, 1, 1])
        bar_col   = c1.selectbox("Categorical column", categoric_cols, key="bar_col")
        top_n     = c2.slider("Top N categories", 5, 30, 10, key="bar_n")
        bar_color = c3.color_picker("Bar colour", "#7c6aff", key="bar_color")

        vc = df[bar_col].value_counts().head(top_n)

        fig, ax = plt.subplots(figsize=(10, 4.5))
        sns.barplot(x=vc.values, y=vc.index.astype(str), palette=[bar_color] * len(vc), ax=ax)
        ax.set_xlabel("Count")
        ax.set_ylabel("")
        ax.set_title(f"Top {top_n} values — {bar_col}", pad=12)
        ax.xaxis.grid(True, linestyle="--", alpha=.5)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)

        # Annotate bars
        for bar, val in zip(ax.patches, vc.values):
            ax.text(
                bar.get_width() + vc.max() * .01,
                bar.get_y() + bar.get_height() / 2,
                f"{val:,}",
                va="center",
                fontsize=8,
                color="#e2e4f0",
            )
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

        with st.expander("Value counts table"):
            vc_df = vc.reset_index()
            vc_df.columns = [bar_col, "count"]
            st.dataframe(vc_df, use_container_width=True, hide_index=True)

# ── TAB 2 — Histogram ─────────────────────────────────────────────────────────
with tab_hist:
    if not numeric_cols:
        st.info("No numeric columns detected in this dataset.")
    else:
        c1, c2, c3 = st.columns([2, 1, 1])
        hist_col   = c1.selectbox("Numeric column", numeric_cols, key="hist_col")
        hist_bins  = c2.slider("Bins", 5, 100, 30, key="hist_bins")
        show_kde   = c3.checkbox("Overlay KDE", value=True, key="hist_kde")

        series = df[hist_col].dropna()
        fig, ax = plt.subplots(figsize=(10, 4.5))

        if show_kde:
            sns.histplot(series, bins=hist_bins, kde=True, color="#7c6aff",
                         line_kws={"color": "#ff6b6b", "lw": 2}, ax=ax)
        else:
            ax.hist(series, bins=hist_bins, color="#7c6aff", edgecolor="#1a1d27", linewidth=.5)

        ax.set_xlabel(hist_col)
        ax.set_ylabel("Frequency")
        ax.set_title(f"Distribution of {hist_col}", pad=12)
        ax.yaxis.grid(True, linestyle="--", alpha=.4)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)

        # Stats annotation
        mean_v, med_v, std_v = series.mean(), series.median(), series.std()
        ax.axvline(mean_v, color="#56d17e", linestyle="--", lw=1.4, label=f"Mean {mean_v:.2f}")
        ax.axvline(med_v,  color="#ffb347",  linestyle=":",  lw=1.4, label=f"Median {med_v:.2f}")
        ax.legend(fontsize=8)
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

        metric_cards([
            (f"{mean_v:.3g}", "Mean"),
            (f"{med_v:.3g}", "Median"),
            (f"{std_v:.3g}", "Std dev"),
            (f"{series.min():.3g}", "Min"),
            (f"{series.max():.3g}", "Max"),
            (f"{series.skew():.3g}", "Skewness"),
        ])

# ── TAB 3 — Correlation Heatmap ───────────────────────────────────────────────
with tab_heat:
    if len(numeric_cols) < 2:
        st.info("At least 2 numeric columns are required for a correlation heatmap.")
    else:
        c1, c2 = st.columns([2, 1])
        heat_cols = c1.multiselect(
            "Columns to include",
            numeric_cols,
            default=numeric_cols[:min(12, len(numeric_cols))],
            key="heat_cols",
        )
        cmap_choice = c2.selectbox(
            "Colour map",
            ["coolwarm", "autumn", "viridis", "magma", "RdYlGn"],
            key="heat_cmap",
        )

        if len(heat_cols) < 2:
            st.warning("Select at least 2 columns.")
        else:
            corr = df[heat_cols].corr()
            mask = np.triu(np.ones_like(corr, dtype=bool))

            fig, ax = plt.subplots(figsize=(max(7, len(heat_cols) * .9), max(5, len(heat_cols) * .8)))
            sns.heatmap(
                corr,
                mask=mask,
                annot=True,
                fmt=".2f",
                cmap=cmap_choice,
                vmin=-1, vmax=1,
                linewidths=.5,
                linecolor="#0f1117",
                annot_kws={"size": 8},
                ax=ax,
                cbar_kws={"shrink": .7},
            )
            ax.set_title("Pearson Correlation Matrix", pad=14)
            plt.xticks(rotation=40, ha="right")
            plt.yticks(rotation=0)
            plt.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

            # Top correlations table
            with st.expander("📋 Strongest correlations"):
                pairs = (
                    corr.where(np.tril(np.ones(corr.shape), k=-1).astype(bool))
                    .stack()
                    .reset_index()
                )
                pairs.columns = ["Feature A", "Feature B", "Correlation"]
                pairs["Abs"] = pairs["Correlation"].abs()
                pairs = pairs.sort_values("Abs", ascending=False).drop(columns="Abs")
                st.dataframe(pairs.head(20).style.format({"Correlation": "{:.4f}"}),
                             use_container_width=True, hide_index=True)

# ── TAB 4 — Scatter Plot ──────────────────────────────────────────────────────
with tab_scatter:
    if len(numeric_cols) < 2:
        st.info("At least 2 numeric columns are required for a scatter plot.")
    else:
        c1, c2, c3 = st.columns(3)
        x_col   = c1.selectbox("X axis", numeric_cols, key="sc_x")
        y_col   = c2.selectbox("Y axis", numeric_cols,
                               index=min(1, len(numeric_cols) - 1), key="sc_y")
        hue_opt = ["None"] + categoric_cols
        hue_col = c3.selectbox("Colour by (optional)", hue_opt, key="sc_hue")

        fig, ax = plt.subplots(figsize=(9, 5))
        hue_data = df[hue_col] if hue_col != "None" else None

        scatter_kw = dict(alpha=.6, edgecolors="none", s=30)
        if hue_data is not None:
            cats = hue_data.unique()
            pal  = {c: ACCENT_PALETTE[i % len(ACCENT_PALETTE)] for i, c in enumerate(cats)}
            for cat, grp in df.groupby(hue_col):
                ax.scatter(grp[x_col], grp[y_col], color=pal[cat], label=str(cat), **scatter_kw)
            ax.legend(title=hue_col, fontsize=7, title_fontsize=8,
                      framealpha=.3, edgecolor=None)
        else:
            ax.scatter(df[x_col], df[y_col], color="#7c6aff", **scatter_kw)

        # Trend line
        try:
            clean = df[[x_col, y_col]].dropna()
            m, b  = np.polyfit(clean[x_col], clean[y_col], 1)
            xs    = np.linspace(clean[x_col].min(), clean[x_col].max(), 200)
            ax.plot(xs, m * xs + b, color="#ff6b6b", lw=1.5, linestyle="--", label="Trend")
        except Exception:
            pass

        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
        ax.set_title(f"{y_col} vs {x_col}", pad=12)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(True, linestyle="--", alpha=.3)
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

# ── TAB 5 — Box Plot ──────────────────────────────────────────────────────────
with tab_box:
    if not numeric_cols:
        st.info("No numeric columns found.")
    else:
        c1, c2 = st.columns([2, 1])
        box_col = c1.selectbox("Numeric column", numeric_cols, key="box_col")
        group_opt = ["None"] + categoric_cols
        group_col = c2.selectbox("Group by (optional)", group_opt, key="box_grp")

        fig, ax = plt.subplots(figsize=(9, 4.5))

        if group_col != "None":
            top_cats = df[group_col].value_counts().head(10).index.tolist()
            filtered = df[df[group_col].isin(top_cats)]
            order    = top_cats
            sns.boxplot(
                data=filtered, x=group_col, y=box_col, order=order,
                palette=ACCENT_PALETTE[:len(order)], width=.5,
                linewidth=1.2, fliersize=3, ax=ax,
            )
            ax.set_xlabel(group_col)
            plt.xticks(rotation=30, ha="right")
        else:
            sns.boxplot(
                y=df[box_col].dropna(), color="#7c6aff",
                width=.4, linewidth=1.2, fliersize=3, ax=ax,
            )
            ax.set_xlabel("")

        ax.set_ylabel(box_col)
        ax.set_title(f"Box plot — {box_col}", pad=12)
        ax.yaxis.grid(True, linestyle="--", alpha=.4)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown(
    '<p style="text-align:center;color:#8b90a8;font-size:.8rem;">'
    "Auto EDA Dashboard · Built with Streamlit, Pandas, Seaborn & Matplotlib"
    "</p>",
    unsafe_allow_html=True,
)

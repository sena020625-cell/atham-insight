import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import re
from datetime import date, timedelta
from fetch_insights import fetch_insights
from save_to_excel import save_to_excel

st.set_page_config(page_title="엣햄 인사이트", page_icon="📊", layout="wide")

METRIC_COLS = ["plays", "reach", "likes", "comments", "saved", "shares"]
METRIC_KR = {
    "plays": "조회수",
    "reach": "도달",
    "likes": "좋아요",
    "comments": "댓글",
    "saved": "저장",
    "shares": "공유",
}

DAY_KR = {0: "월요일", 1: "화요일", 2: "수요일", 3: "목요일", 4: "금요일", 5: "토요일", 6: "일요일"}
DAY_ORDER = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]


def safe_int(val):
    try:
        if pd.isna(val):
            return 0
        return int(val)
    except:
        return 0


def safe_float(val):
    try:
        if pd.isna(val):
            return 0.0
        return float(val)
    except:
        return 0.0


def extract_hashtags(text):
    if pd.isna(text):
        return []
    return re.findall(r'#\w+', text)


def format_change(val):
    if pd.isna(val):
        return "-"
    arrow = "↑" if val >= 0 else "↓"
    return f"{arrow} {abs(val):.1f}%"


def fmt_date(d):
    return f"{d.month}/{d.day}"


def pct_diff(this_val, last_val):
    if last_val == 0:
        return None
    return (this_val - last_val) / last_val * 100


def _render_reel_card(row, style="best"):
    caption_text = str(row["caption"]) if pd.notna(row.get("caption")) and row.get("caption") else "(캡션 없음)"
    ts = row["timestamp"].strftime("%Y-%m-%d") if pd.notna(row.get("timestamp")) else ""
    permalink = str(row.get("permalink", "")) if pd.notna(row.get("permalink")) else ""

    if style == "best":
        border_color = "#10B981"
        bg_color = "#F0FDF4"
    else:
        border_color = "#EF4444"
        bg_color = "#FEF2F2"

    st.markdown(
        f'<div style="border-left:4px solid {border_color};background:{bg_color};'
        f'padding:10px 14px;border-radius:6px;margin-bottom:12px;">'
        f'<small style="color:#555;">📅 게시일자</small><br/><b>{ts}</b></div>',
        unsafe_allow_html=True,
    )

    st.markdown("**캡션**")
    st.write(caption_text)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("👁️ 조회수", f"{safe_int(row.get('plays', 0)):,}")
    m2.metric("📡 도달", f"{safe_int(row.get('reach', 0)):,}")
    m3.metric("❤️ 좋아요", f"{safe_int(row.get('likes', 0)):,}")
    m4.metric("💬 댓글", f"{safe_int(row.get('comments', 0)):,}")

    m5, m6, m7, m8 = st.columns(4)
    m5.metric("🔖 저장", f"{safe_int(row.get('saved', 0)):,}")
    m6.metric("📤 공유", f"{safe_int(row.get('shares', 0)):,}")
    if "참여율" in row.index:
        m7.metric("참여율", f"{safe_float(row['참여율']):.2f}%")
    if "반복시청률" in row.index:
        m8.metric("반복시청률", f"{safe_float(row['반복시청률']):.2f}%")

    if permalink:
        st.link_button("🔗 릴스 보기", permalink)


@st.cache_data(show_spinner="Instagram 데이터 불러오는 중...")
def load_data() -> pd.DataFrame:
    return fetch_insights()


# ── 헤더 ──────────────────────────────────────────────────────────────────────
st.title("📊 엣햄 인사이트 대시보드")
st.markdown("##### 📅 매주 월요일 보고용 — 지난주 인사이트")
st.caption(f"오늘: {date.today().strftime('%Y년 %m월 %d일')}")

col_refresh, col_export = st.columns([1, 1])
with col_refresh:
    if st.button("🔄 데이터 새로고침"):
        st.cache_data.clear()
        st.rerun()

# ── 데이터 로드 ───────────────────────────────────────────────────────────────
df = load_data()

if df.empty:
    st.warning("릴스 데이터가 없습니다. .env 설정을 확인해주세요.")
    st.stop()

# ── 엑셀 저장 버튼 ────────────────────────────────────────────────────────────
with col_export:
    if st.button("💾 엑셀로 저장"):
        with st.spinner("저장 중..."):
            path = save_to_excel(df)
        st.success(f"저장 완료: {path}")

# ── 날짜 범위 ─────────────────────────────────────────────────────────────────
today = date.today()
this_week_monday = today - timedelta(days=today.weekday())
last_week_monday = this_week_monday - timedelta(days=7)
last_week_sunday = this_week_monday - timedelta(days=1)
prev_week_monday = last_week_monday - timedelta(days=7)
prev_week_sunday = last_week_monday - timedelta(days=1)

last_week_df = df[
    (df["timestamp"].dt.date >= last_week_monday) &
    (df["timestamp"].dt.date <= last_week_sunday)
].copy()

prev_week_df = df[
    (df["timestamp"].dt.date >= prev_week_monday) &
    (df["timestamp"].dt.date <= prev_week_sunday)
].copy()

# ── 지난주 인사이트 요약 ──────────────────────────────────────────────────────
st.markdown("## 📋 지난주 인사이트 요약")
lw_range_str = f"{fmt_date(last_week_monday)} ~ {fmt_date(last_week_sunday)}"
pw_range_str = f"{fmt_date(prev_week_monday)} ~ {fmt_date(prev_week_sunday)}"
st.caption(f"지난주: **{lw_range_str}**  |  비교(지지난주): {pw_range_str}")

if last_week_df.empty:
    st.info("지난주 게시물이 없어요 🌱")
else:
    lw_posts = len(last_week_df)
    lw_plays = safe_int(last_week_df["plays"].sum())
    lw_reach = safe_int(last_week_df["reach"].sum())
    lw_eng = safe_float(last_week_df["참여율"].mean()) if "참여율" in last_week_df.columns else None

    pw_posts = len(prev_week_df)
    pw_plays = safe_int(prev_week_df["plays"].sum()) if not prev_week_df.empty else 0
    pw_reach = safe_int(prev_week_df["reach"].sum()) if not prev_week_df.empty else 0
    pw_eng = (
        safe_float(prev_week_df["참여율"].mean())
        if ("참여율" in prev_week_df.columns and not prev_week_df.empty)
        else None
    )

    delta_posts = lw_posts - pw_posts
    delta_plays_pct = pct_diff(lw_plays, pw_plays)
    delta_reach_pct = pct_diff(lw_reach, pw_reach)
    delta_eng = (lw_eng - pw_eng) if (lw_eng is not None and pw_eng is not None) else None

    with st.container(border=True):
        kc1, kc2, kc3, kc4 = st.columns(4)
        kc1.metric(
            "📌 게시물 수",
            f"{lw_posts}개",
            delta=f"{delta_posts:+d}개" if delta_posts != 0 else "전주 동일",
            delta_color="normal",
        )
        kc2.metric(
            "👁️ 총 조회수",
            f"{lw_plays:,}",
            delta=f"{delta_plays_pct:+.1f}%" if delta_plays_pct is not None else None,
            delta_color="normal",
        )
        kc3.metric(
            "📡 총 도달",
            f"{lw_reach:,}",
            delta=f"{delta_reach_pct:+.1f}%" if delta_reach_pct is not None else None,
            delta_color="normal",
        )
        if lw_eng is not None:
            kc4.metric(
                "💬 평균 참여율",
                f"{lw_eng:.2f}%",
                delta=f"{delta_eng:+.2f}%p" if delta_eng is not None else None,
                delta_color="normal",
            )

# ── 지난주 베스트 & 워스트 릴스 ──────────────────────────────────────────────
st.divider()
st.markdown("## 🎯 지난주 베스트 & 워스트 릴스")

if last_week_df.empty:
    st.info("지난주에 업로드된 릴스가 없어요")
else:
    lw_plays_sorted = (
        last_week_df.dropna(subset=["plays"])
        .sort_values("plays", ascending=False)
        .reset_index(drop=True)
    )
    n_reels = len(lw_plays_sorted)

    if n_reels == 0:
        st.info("지난주에 업로드된 릴스가 없어요")
    elif n_reels == 1:
        col_only, col_gap = st.columns(2)
        with col_only:
            st.markdown("#### 🌟 지난주 베스트 릴스")
            st.caption("지난주 조회수 1위")
            _render_reel_card(lw_plays_sorted.iloc[0], style="best")
        with col_gap:
            st.info("비교할 다른 릴스가 없어요")
    else:
        col_best, col_worst = st.columns(2)
        with col_best:
            st.markdown("#### 🌟 지난주 베스트 릴스")
            st.caption("지난주 조회수 1위")
            _render_reel_card(lw_plays_sorted.iloc[0], style="best")
        with col_worst:
            st.markdown("#### 📉 지난주 워스트 릴스")
            st.caption("지난주 조회수 최하위")
            _render_reel_card(lw_plays_sorted.iloc[-1], style="worst")

# ── 기간 필터 ─────────────────────────────────────────────────────────────────
st.divider()
st.subheader("📅 기간 필터")

min_date = df["timestamp"].min().date()
max_date = df["timestamp"].max().date()

col_start, col_end = st.columns(2)
with col_start:
    start_date = st.date_input("시작일", value=min_date, min_value=min_date, max_value=max_date)
with col_end:
    end_date = st.date_input("종료일", value=max_date, min_value=min_date, max_value=max_date)

filtered_df = df[
    (df["timestamp"].dt.date >= start_date) &
    (df["timestamp"].dt.date <= end_date)
].copy()

if filtered_df.empty:
    st.warning("선택한 기간에 데이터가 없습니다.")
    st.stop()

st.caption(f"선택 기간 릴스: {len(filtered_df)}개")

# ── 전체 합계 KPI ─────────────────────────────────────────────────────────────
st.divider()
st.subheader("전체 합계")
kpi_cols = st.columns(len(METRIC_COLS))
for col, metric in zip(kpi_cols, METRIC_COLS):
    val = safe_int(filtered_df[metric].sum()) if filtered_df[metric].notna().any() else 0
    col.metric(METRIC_KR[metric], f"{val:,}")

st.markdown("**📈 평균 성과율**")
rate_cols = st.columns(3)
if "참여율" in filtered_df.columns:
    rate_cols[0].metric("참여율", f"{filtered_df['참여율'].mean():.2f}%", help="(좋아요+댓글+저장+공유) / 도달 × 100")
    rate_cols[1].metric("공유율", f"{filtered_df['공유율'].mean():.2f}%", help="공유 / 도달 × 100")
    rate_cols[2].metric("조회완료율", f"{filtered_df['조회완료율'].mean():.2f}%", help="조회수 / 도달 × 100")

# ── 콘텐츠 분석 ───────────────────────────────────────────────────────────────
st.divider()
st.subheader("🎬 콘텐츠 분석")

# 조회수 상위 5개 릴스
st.markdown("**🏆 조회수 상위 5개 릴스**")
plays_df = filtered_df.dropna(subset=["plays"])
top5 = plays_df.nlargest(5, "plays").reset_index(drop=True) if not plays_df.empty else filtered_df.head(5)

for _, row in top5.iterrows():
    with st.container(border=True):
        c1, c2, c3, c4, c5, c6, c7 = st.columns([3, 1, 1, 1, 1, 1, 1])
        caption = row["caption"] if row["caption"] else "(캡션 없음)"
        ts = row["timestamp"].strftime("%Y-%m-%d") if pd.notna(row["timestamp"]) else ""
        c1.markdown(f"**{caption}**  \n`{ts}`  \n[릴스 보기]({row['permalink']})")
        c2.metric("조회수", f"{safe_int(row['plays']):,}")
        c3.metric("도달", f"{safe_int(row['reach']):,}")
        c4.metric("참여율", f"{safe_float(row.get('참여율', 0)):.2f}%" if "참여율" in row else "N/A")
        c5.metric("공유율", f"{safe_float(row.get('공유율', 0)):.2f}%" if "공유율" in row else "N/A")
        c6.metric("조회완료율", f"{safe_float(row.get('조회완료율', 0)):.2f}%" if "조회완료율" in row else "N/A")
        c7.metric("저장", f"{safe_int(row['saved']):,}")

# 릴스별 지표 비교 막대 그래프
st.markdown("**📊 릴스별 지표 비교**")
metric_options = METRIC_COLS + (["참여율", "공유율", "조회완료율"] if "참여율" in filtered_df.columns else [])
metric_labels = {**METRIC_KR, "참여율": "참여율(%)", "공유율": "공유율(%)", "조회완료율": "조회완료율(%)"}

selected_metric = st.selectbox(
    "지표 선택",
    metric_options,
    format_func=lambda x: metric_labels.get(x, x),
)

bar_df = filtered_df.copy()
bar_df["label"] = bar_df["timestamp"].dt.strftime("%m/%d") + " " + bar_df["caption"].str[:15]
bar_df = bar_df.sort_values("timestamp")

fig_bar = px.bar(
    bar_df,
    x="label",
    y=selected_metric,
    title=f"릴스별 {metric_labels.get(selected_metric, selected_metric)}",
    labels={"label": "릴스", selected_metric: metric_labels.get(selected_metric, selected_metric)},
    color=selected_metric,
    color_continuous_scale="Blues",
)
fig_bar.update_layout(xaxis_tickangle=-45, showlegend=False)
st.plotly_chart(fig_bar, use_container_width=True, key="bar_chart")

# 조회수/도달 추이 라인 차트
st.markdown("**📈 조회수 / 도달 추이**")
trend_df = filtered_df.sort_values("timestamp").copy()
trend_df["label"] = trend_df["timestamp"].dt.strftime("%Y-%m-%d")

fig_line = go.Figure()
fig_line.add_trace(go.Scatter(
    x=trend_df["label"], y=trend_df["plays"],
    mode="lines+markers", name="조회수", line=dict(color="#4C9BE8", width=2),
))
fig_line.add_trace(go.Scatter(
    x=trend_df["label"], y=trend_df["reach"],
    mode="lines+markers", name="도달", line=dict(color="#F97316", width=2),
))
fig_line.update_layout(
    xaxis_title="게시일", yaxis_title="수치",
    xaxis_tickangle=-45, legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
st.plotly_chart(fig_line, use_container_width=True, key="line_chart")

# ── 요일/시간대 분석 ──────────────────────────────────────────────────────────
st.divider()
st.subheader("🗓️ 요일/시간대 분석")

dow_df = filtered_df.copy()
dow_df["요일_num"] = dow_df["timestamp"].dt.dayofweek
dow_df["시간"] = dow_df["timestamp"].dt.hour

heatmap_data = dow_df.groupby(["요일_num", "시간"])["plays"].mean().reset_index()

if heatmap_data.empty:
    st.info("요일/시간대 데이터가 없습니다.")
else:
    # 7×24 전체 행렬 생성 (데이터 없는 셀은 NaN → 회색으로 표시)
    heatmap_full = pd.DataFrame(index=range(7), columns=range(24), dtype=float)
    for _, r in heatmap_data.iterrows():
        heatmap_full.at[int(r["요일_num"]), int(r["시간"])] = r["plays"]
    heatmap_full.index = [DAY_KR[i] for i in heatmap_full.index]
    heatmap_full = heatmap_full.reindex(DAY_ORDER)
    heatmap_full.columns = [f"{c}시" for c in heatmap_full.columns]

    text_matrix = [
        [f"{int(v):,}" if pd.notna(v) else "" for v in heatmap_full.iloc[ri]]
        for ri in range(len(heatmap_full))
    ]

    fig_heatmap = go.Figure(go.Heatmap(
        z=heatmap_full.values,
        x=list(heatmap_full.columns),
        y=list(heatmap_full.index),
        text=text_matrix,
        texttemplate="%{text}",
        textfont=dict(size=9),
        colorscale=[[0.0, "#D6EAF8"], [1.0, "#1A5276"]],
        colorbar=dict(title="평균 조회수"),
        hoverongaps=False,
    ))
    fig_heatmap.update_layout(
        title="요일 × 시간대 평균 조회수 히트맵",
        xaxis_title="시간대",
        yaxis_title="요일",
        plot_bgcolor="#CCCCCC",
        height=320,
    )
    st.plotly_chart(fig_heatmap, use_container_width=True, key="heatmap")

# ── 해시태그 성과 분석 ────────────────────────────────────────────────────────
st.divider()
st.subheader("🏷️ 해시태그 성과 분석")
st.markdown("**🔥 조회수 잘 나온 영상의 해시태그 TOP 5**")
st.caption("전체 영상 중 조회수 상위 30% 영상에서 가장 많이 등장한 해시태그")

plays_top30_df = filtered_df.dropna(subset=["plays"]).sort_values("plays", ascending=False)
top30_count = max(1, int(len(plays_top30_df) * 0.3))
top30_df = plays_top30_df.head(top30_count).copy()

hash_cols_top = ["caption", "plays"]
if "참여율" in filtered_df.columns:
    hash_cols_top.append("참여율")

top30_hash_src = top30_df[hash_cols_top].copy()
top30_hash_src["tags"] = top30_hash_src["caption"].apply(extract_hashtags)
top30_hash_exploded = top30_hash_src.explode("tags").dropna(subset=["tags"])
top30_hash_exploded = top30_hash_exploded[top30_hash_exploded["tags"].str.len() > 1]

if top30_hash_exploded.empty:
    st.info("조회수 상위 30% 영상에서 해시태그를 찾을 수 없습니다.")
else:
    tag_agg = top30_hash_exploded.groupby("tags", as_index=False).agg(
        사용_횟수=("plays", "count"),
        평균_조회수=("plays", "mean"),
    )
    if "참여율" in top30_hash_exploded.columns:
        tag_eng = top30_hash_exploded.groupby("tags", as_index=False)["참여율"].mean()
        tag_eng.columns = ["tags", "평균_참여율(%)"]
        tag_agg = tag_agg.merge(tag_eng, on="tags")

    top5_tags = (
        tag_agg
        .nlargest(5, "사용_횟수")
        .sort_values("평균_조회수", ascending=False)
        .reset_index(drop=True)
    )
    top5_tags = top5_tags.rename(columns={"tags": "해시태그"})
    top5_tags["평균_조회수"] = top5_tags["평균_조회수"].round(0).astype(int)
    if "평균_참여율(%)" in top5_tags.columns:
        top5_tags["평균_참여율(%)"] = top5_tags["평균_참여율(%)"].round(2)

    st.dataframe(top5_tags, use_container_width=True, hide_index=True)

# ── 주별 성과 분석 ────────────────────────────────────────────────────────────
st.divider()
st.subheader("📅 주별 성과 분석")

weekly_src = filtered_df.copy()
weekly_src["week_start"] = (
    weekly_src["timestamp"] - pd.to_timedelta(weekly_src["timestamp"].dt.dayofweek, unit="D")
).dt.normalize()

weekly_agg = weekly_src.groupby("week_start", as_index=False).agg(
    총조회수=("plays", "sum"),
    총도달=("reach", "sum"),
)

if "참여율" in weekly_src.columns:
    weekly_eng = weekly_src.groupby("week_start", as_index=False)["참여율"].mean()
    weekly_eng.columns = ["week_start", "평균참여율(%)"]
    weekly_agg = weekly_agg.merge(weekly_eng, on="week_start")

weekly_agg = weekly_agg[weekly_agg["총조회수"] > 0].reset_index(drop=True)
weekly_agg["week_label"] = weekly_agg["week_start"].dt.strftime("%Y-%m-%d")

weekly_agg["조회수_변화율"] = weekly_agg["총조회수"].pct_change() * 100
weekly_agg["도달_변화율"] = weekly_agg["총도달"].pct_change() * 100
if "평균참여율(%)" in weekly_agg.columns:
    weekly_agg["참여율_변화율"] = weekly_agg["평균참여율(%)"].pct_change() * 100

# 주별 추이 라인 차트
fig_weekly = go.Figure()
fig_weekly.add_trace(go.Scatter(
    x=weekly_agg["week_label"], y=weekly_agg["총조회수"],
    mode="lines+markers", name="총 조회수", line=dict(color="#4C9BE8", width=2),
))
fig_weekly.add_trace(go.Scatter(
    x=weekly_agg["week_label"], y=weekly_agg["총도달"],
    mode="lines+markers", name="총 도달", line=dict(color="#F97316", width=2),
))
if "평균참여율(%)" in weekly_agg.columns:
    fig_weekly.add_trace(go.Scatter(
        x=weekly_agg["week_label"], y=weekly_agg["평균참여율(%)"],
        mode="lines+markers", name="평균 참여율(%)",
        line=dict(color="#10B981", width=2),
        yaxis="y2",
    ))
    fig_weekly.update_layout(
        yaxis2=dict(title="참여율(%)", overlaying="y", side="right", showgrid=False),
    )

fig_weekly.update_layout(
    title="주별 총 조회수 / 도달 / 평균 참여율",
    xaxis_title="주 시작일 (월요일 기준)",
    yaxis_title="수치",
    xaxis_tickangle=-45,
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
st.plotly_chart(fig_weekly, use_container_width=True, key="weekly_line")

# 주별 요약 테이블
summary_df = weekly_agg.copy()
summary_df = summary_df.rename(columns={
    "week_label": "주 시작일",
    "총조회수": "총 조회수",
    "총도달": "총 도달",
    "평균참여율(%)": "평균 참여율(%)",
    "조회수_변화율": "조회수 증감",
    "도달_변화율": "도달 증감",
    "참여율_변화율": "참여율 증감",
})

for change_col in ["조회수 증감", "도달 증감", "참여율 증감"]:
    if change_col in summary_df.columns:
        summary_df[change_col] = summary_df[change_col].apply(format_change)

display_cols = ["주 시작일", "총 조회수", "총 도달"]
if "평균 참여율(%)" in summary_df.columns:
    display_cols.append("평균 참여율(%)")
    summary_df["평균 참여율(%)"] = summary_df["평균 참여율(%)"].round(2)

display_cols += [c for c in ["조회수 증감", "도달 증감", "참여율 증감"] if c in summary_df.columns]

summary_df["총 조회수"] = summary_df["총 조회수"].apply(lambda x: f"{int(x):,}" if pd.notna(x) else "-")
summary_df["총 도달"] = summary_df["총 도달"].apply(lambda x: f"{int(x):,}" if pd.notna(x) else "-")

st.markdown("**주별 요약 데이터**")
st.dataframe(summary_df[display_cols], use_container_width=True)

# ── 원본 데이터 테이블 ────────────────────────────────────────────────────────
st.divider()
with st.expander("📋 전체 데이터 보기"):
    display = filtered_df.copy()
    display["timestamp"] = display["timestamp"].dt.strftime("%Y-%m-%d %H:%M")
    display.rename(columns={**{"media_id": "ID", "timestamp": "게시일시",
                               "caption": "캡션", "permalink": "링크"},
                             **{k: v for k, v in METRIC_KR.items()}}, inplace=True)
    st.dataframe(display, use_container_width=True)

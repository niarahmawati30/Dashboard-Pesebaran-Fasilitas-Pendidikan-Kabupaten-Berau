import pandas as pd
import streamlit as st
import geopandas as gpd
import folium
import plotly.express as px
from streamlit_folium import st_folium

# PENGATURAN HALAMAN
st.set_page_config(
    page_title="Dashboard Pendidikan Berau",
    layout="wide"
)

st.title("🏫 Dashboard Sebaran Fasilitas Pendidikan Kabupaten Berau")

# MEMBACA DATA
DATA_FILE = "Sekolah2.geojson"

@st.cache_data
def load_data():
    sekolah = gpd.read_file(DATA_FILE)
    kecamatan = gpd.read_file("Batas_Kecamatan2.geojson")
    return sekolah, kecamatan

sekolah, kecamatan = load_data()

# Samakan format nama kecamatan

sekolah["Kecamatan"] = (
    sekolah["Kecamatan"]
    .astype(str)
    .str.upper()
    .str.strip()
)

kecamatan["KECAMATAN"] = (
    kecamatan["KECAMATAN"]
    .astype(str)
    .str.upper()
    .str.strip()
)

# Perbaiki nama yang berbeda
sekolah["Kecamatan"] = sekolah["Kecamatan"].replace({
    "PULAU MARATUA": "MARATUA",
    "BIDUK-BIDUK": "BIDUK BIDUK"
})

# Hitung jumlah sekolah per kecamatan
jumlah_sekolah = (
    sekolah.groupby("Kecamatan")
    .size()
    .reset_index(name="Jumlah")
)

# Gabungkan ke layer kecamatan
kecamatan = kecamatan.merge(
    jumlah_sekolah,
    left_on="KECAMATAN",
    right_on="Kecamatan",
    how="left"
)

kecamatan["Jumlah"] = kecamatan["Jumlah"].fillna(0)
kecamatan["penduduk"] = kecamatan["penduduk"].fillna(0)

kecamatan["Sekolah_per_1000_Penduduk"] = (
    kecamatan["Jumlah"] /
    kecamatan["penduduk"]
) * 1000

def status_pelayanan(rasio):

    if rasio < 0.5:
        return "🔴 Rendah"

    elif rasio < 1:
        return "🟡 Sedang"

    else:
        return "🟢 Baik"


kecamatan["Status"] = kecamatan[
    "Sekolah_per_1000_Penduduk"
].apply(status_pelayanan)

# SIDEBAR
st.sidebar.title("🎛️ Filter Data")

# Filter Kecamatan
list_kecamatan = ["Semua"] + sorted(
    sekolah["Kecamatan"].dropna().unique().tolist()
)

pilih_kecamatan = st.sidebar.selectbox(
    "Pilih Kecamatan",
    list_kecamatan
)

# Filter Status
list_status = ["Semua"] + sorted(
    sekolah["Status"].dropna().unique().tolist()
)

pilih_status = st.sidebar.selectbox(
    "Pilih Status",
    list_status
)
# Filter Akreditasi
list_akreditasi = ["Semua"] + sorted(
    sekolah["Akreditasi"].dropna().astype(str).unique().tolist()
)

pilih_akreditasi = st.sidebar.selectbox(
    "Pilih Akreditasi",
    list_akreditasi
)
cari_sekolah = st.sidebar.text_input(
    "🔍 Cari Nama Sekolah"
)

# Terapkan Filter
data_filter = sekolah.copy()

if cari_sekolah:

    data_filter = data_filter[
        data_filter["Nama"]
        .str.contains(
            cari_sekolah,
            case=False,
            na=False
        )
    ]

if pilih_kecamatan != "Semua":
    data_filter = data_filter[
        data_filter["Kecamatan"] == pilih_kecamatan
    ]

if pilih_status != "Semua":
    data_filter = data_filter[
        data_filter["Status"] == pilih_status
    ]
if pilih_akreditasi != "Semua":
    data_filter = data_filter[
        data_filter["Akreditasi"].astype(str)
        == pilih_akreditasi
    ]

  # =====================================
# UPDATE DATA
# =====================================

st.sidebar.markdown("---")
st.sidebar.subheader("📂 Update Data")

uploaded_file = st.sidebar.file_uploader(
    "Upload Data Sekolah (.xlsx)",
    type=["xlsx"]
)

if uploaded_file is not None:

    excel = pd.read_excel(uploaded_file)

    st.subheader("📄 Preview Data Baru")
    st.dataframe(excel.head())

    # Validasi kolom
    kolom_wajib = [
        "Nama",
        "NPSN",
        "Status",
        "Akreditasi",
        "Kecamatan",
        "Kelurahan",
        "Email",
        "Lintang",
        "Bujur"
    ]

    kurang = [
        k for k in kolom_wajib
        if k not in excel.columns
    ]

    if kurang:

        st.error(
            f"Kolom berikut belum ada:\n{', '.join(kurang)}"
        )

    else:

        if st.sidebar.button("💾 Simpan Data"):

            sekolah_baru = gpd.GeoDataFrame(

                excel,

                geometry=gpd.points_from_xy(
                    excel["Bujur"],
                    excel["Lintang"]
                ),

                crs="EPSG:4326"

            )

            sekolah_baru.to_file(
                DATA_FILE,
                driver="GeoJSON"
            )

            st.success(
                "✅ Data berhasil diperbarui."
            )

            st.rerun()

# KPI

total = len(data_filter)

negeri = len(
    data_filter[
        data_filter["Status"].str.lower() == "negeri"
    ]
)

swasta = len(
    data_filter[
        data_filter["Status"].str.lower() == "swasta"
    ]
)

total_penduduk = int(kecamatan["penduduk"].sum())

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Sekolah", total)
col2.metric("Sekolah Negeri", negeri)
col3.metric("Sekolah Swasta", swasta)
col4.metric(
    "Total Penduduk",
    f"{total_penduduk:,}"
)

st.markdown("---")
# FUNGSI WARNA CHOROPLETH
def warna_kecamatan(jumlah):

    if jumlah <= 10:
        return "#4CAF50"      # Hijau muda

    elif jumlah <= 20:
        return "#FFEB3B"      # Kuning

    elif jumlah <= 30:
        return "#FF9800"      # Oranye

    elif jumlah <= 40:
        return "#F44336"      # Merah-oranye

    else:
        return "#7B1FA2"      # Merah tua*
    
# PETA
st.subheader("🗺️ Peta Sebaran Sekolah")

m = folium.Map(
    location=[
        data_filter.geometry.y.mean(),
        data_filter.geometry.x.mean()
    ],
    zoom_start=8,
    tiles="OpenStreetMap"
)

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri",
    name="Satelit"
).add_to(m)

folium.GeoJson(
    kecamatan,
    style_function=lambda feature: {
        "fillColor": warna_kecamatan(
            feature["properties"]["Jumlah"]
        ),
        "color": "black",
        "weight": 1,
        "fillOpacity": 1
    },
 tooltip=folium.GeoJsonTooltip(
    fields=[
        "KECAMATAN",
        "Jumlah",
        "penduduk"
    ],
    aliases=[
        "Kecamatan",
        "Jumlah Sekolah",
        "Jumlah Penduduk"
    ]
)
).add_to(m)

# Titik Sekolah

for _, row in data_filter.iterrows():

    status = str(row["Status"]).lower()

    if status == "negeri":
        warna = "#4CAF50"
    else:
        warna = "#F44336"

    popup_text = f"""
<div style="width:280px">

<h4 style="color:#1976D2;">
🏫 {row.get('Nama','-')}
</h4>

<hr>

<b>NPSN:</b> {row.get('NPSN','-')}<br>

<b>Status:</b> {row.get('Status','-')}<br>

<b>Akreditasi:</b> {row.get('Akreditasi','-')}<br>

<b>Kecamatan:</b> {row.get('Kecamatan','-')}<br>

<b>Kelurahan:</b> {row.get('Kelurahan','-')}<br>

<b>Email:</b> {row.get('Email','-')}

</div>
"""

    folium.CircleMarker(
    location=[
        row.geometry.y,
        row.geometry.x
    ],
    radius=6,
    color="black",
    weight=1,
    fill=True,
    fill_color=warna,
    fill_opacity=1,
    popup=folium.Popup(
        popup_text,
        max_width=350
    ),
    tooltip=row["Nama"]
).add_to(m)
    
legend_html = """
<div style="
position: fixed;
bottom: 40px;
left: 20px;
z-index:9999;
font-size:14px;
font-family:Arial;
color:white;
text-shadow: 1px 1px 3px black;
">
<b>🗂️ LEGENDA</b><br><br>

🟢 Sekolah Negeri<br>
🔴 Sekolah Swasta<br><br>

<b>Jumlah Sekolah</b><br>

<span style="
display:inline-block;
width:20px;
height:12px;
background:#4CAF50;
"></span> 0 - 10<br>

<span style="
display:inline-block;
width:20px;
height:12px;
background:#FFEB3B;
"></span> 11 - 20<br>

<span style="
display:inline-block;
width:20px;
height:12px;
background:#FF9800;
"></span> 21 - 30<br>

<span style="
display:inline-block;
width:20px;
height:12px;
background:#F44336;
"></span> 31 - 40<br>

<span style="
display:inline-block;
width:20px;
height:12px;
background:#7B1FA2;
"></span> > 40

</div>
"""

m.get_root().html.add_child(
    folium.Element(legend_html)
)

folium.LayerControl().add_to(m)

st_folium(
    m,
    width=1400,
    height=600
)

# ====================================
# GRAFIK
# ====================================
st.markdown("---")

st.subheader("📊 Jumlah Sekolah per Kecamatan")

grafik_sekolah = (
    data_filter
    .groupby("Kecamatan")
    .size()
    .reset_index(name="Jumlah Sekolah")
)

fig_sekolah = px.bar(
    grafik_sekolah,
    x="Kecamatan",
    y="Jumlah Sekolah",
    text="Jumlah Sekolah"
)

st.plotly_chart(
    fig_sekolah,
    use_container_width=True
)

st.markdown("---")

st.markdown(
"""
<center>

Dashboard WebGIS Sebaran Fasilitas Pendidikan Kabupaten Berau

Dikembangkan menggunakan

<b>Python • Streamlit • GeoPandas • Folium • Leaflet • QGIS</b>

</center>
""",
unsafe_allow_html=True
)

# ====================================
# TABEL
# ====================================
st.subheader("📋 Statistik Sekolah")

st.dataframe(
    grafik_sekolah,
    use_container_width=True
)
st.subheader("📊 Analisis Sekolah dan Penduduk")

analisis = (
    kecamatan[
        [
            "KECAMATAN",
            "penduduk",
            "Jumlah",
            "Sekolah_per_1000_Penduduk",
            "Status"
        ]
    ]
    .drop_duplicates(subset="KECAMATAN")
    .sort_values("KECAMATAN")
)



analisis["Sekolah_per_1000_Penduduk"] = (
    analisis["Sekolah_per_1000_Penduduk"].round(2)
)
st.dataframe(
    analisis,
    use_container_width=True
)

csv = analisis.to_csv(index=False).encode("utf-8")

st.download_button(
    "📥 Download Statistik",
    csv,
    "Statistik_Pendidikan_Berau.csv",
    "text/csv"
)
st.markdown("---")

st.subheader("📊 Distribusi Akreditasi Sekolah")

grafik_akreditasi = (
    data_filter
    .groupby("Akreditasi")
    .size()
    .reset_index(name="Jumlah")
)

fig_akreditasi = px.pie(
    grafik_akreditasi,
    names="Akreditasi",
    values="Jumlah",
    hole=0.4
)

st.plotly_chart(
    fig_akreditasi,
    use_container_width=True
)
import os
from datetime import datetime
from pathlib import Path
import sqlite3
import hashlib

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
# ============================================================
# SISTEM REGISTRASI & LOGIN PENGGUNA
# ============================================================

DB_FILE = "users.db"


# ------------------------------------------------------------
# DATABASE
# ------------------------------------------------------------

def init_database():

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


init_database()


# ------------------------------------------------------------
# HASH PASSWORD
# ------------------------------------------------------------

def hash_password(password):

    return hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()


# ------------------------------------------------------------
# CEK USERNAME
# ------------------------------------------------------------

def username_exists(username):

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE username = ?",
        (username,)
    )

    result = cursor.fetchone()

    conn.close()

    return result is not None


# ------------------------------------------------------------
# CEK EMAIL
# ------------------------------------------------------------

def email_exists(email):

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE email = ?",
        (email,)
    )

    result = cursor.fetchone()

    conn.close()

    return result is not None


# ------------------------------------------------------------
# BUAT AKUN
# ------------------------------------------------------------

def register_user(username, email, password):

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO users
        (username, email, password, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (
            username,
            email,
            hash_password(password),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
    )

    conn.commit()
    conn.close()


# ------------------------------------------------------------
# CEK LOGIN
# ------------------------------------------------------------

def check_login(username, password):

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, username, email
        FROM users
        WHERE username = ?
        AND password = ?
        """,
        (
            username,
            hash_password(password)
        )
    )

    result = cursor.fetchone()

    conn.close()

    return result


# ------------------------------------------------------------
# SESSION
# ------------------------------------------------------------

if "logged_in" not in st.session_state:

    st.session_state.logged_in = False

if "username" not in st.session_state:

    st.session_state.username = ""


# ------------------------------------------------------------
# HALAMAN REGISTRASI
# ------------------------------------------------------------

def register_page():

    st.markdown(
        """
        <div style="
            max-width:500px;
            margin:40px auto 20px auto;
            text-align:center;
        ">

        <h1>📝</h1>

        <h2>Buat Akun</h2>

        <p>
        Daftar terlebih dahulu untuk mengakses
        WebGIS Pendidikan Kabupaten Berau.
        </p>

        </div>
        """,
        unsafe_allow_html=True
    )

    username = st.text_input(
        "👤 Username",
        key="register_username"
    )

    email = st.text_input(
        "📧 Email",
        key="register_email"
    )

    password = st.text_input(
        "🔑 Password",
        type="password",
        key="register_password"
    )

    confirm_password = st.text_input(
        "🔑 Konfirmasi Password",
        type="password",
        key="register_confirm_password"
    )

    if st.button(
        "📝 Daftar",
        use_container_width=True
    ):

        username = username.strip()
        email = email.strip().lower()

        if not username or not email or not password:

            st.error(
                "❌ Semua kolom wajib diisi."
            )

        elif len(username) < 3:

            st.error(
                "❌ Username minimal 3 karakter."
            )

        elif len(password) < 6:

            st.error(
                "❌ Password minimal 6 karakter."
            )

        elif password != confirm_password:

            st.error(
                "❌ Konfirmasi password tidak sama."
            )

        elif username_exists(username):

            st.error(
                "❌ Username sudah digunakan."
            )

        elif email_exists(email):

            st.error(
                "❌ Email sudah terdaftar."
            )

        else:

            register_user(
                username,
                email,
                password
            )

            st.success(
                "✅ Akun berhasil dibuat!"
            )

            st.info(
                "Silakan login menggunakan akun yang baru dibuat."
            )

            st.session_state.page = "login"

            st.rerun()


    st.markdown("---")

    if st.button(
        "🔐 Sudah punya akun? Login",
        use_container_width=True
    ):

        st.session_state.page = "login"

        st.rerun()


# ------------------------------------------------------------
# HALAMAN LOGIN
# ------------------------------------------------------------

def login_page():

    st.markdown(
        """
        <div style="
            max-width:500px;
            margin:40px auto 20px auto;
            text-align:center;
        ">

        <h1>🏫</h1>

        <h2>WebGIS Pendidikan Berau</h2>

        <p>
        Silakan login untuk mengakses dashboard.
        </p>

        </div>
        """,
        unsafe_allow_html=True
    )

    username = st.text_input(
        "👤 Username",
        key="login_username"
    )

    password = st.text_input(
        "🔑 Password",
        type="password",
        key="login_password"
    )

    if st.button(
        "🔐 Login",
        use_container_width=True
    ):

        user = check_login(
            username.strip(),
            password
        )

        if user:

            st.session_state.logged_in = True

            st.session_state.username = user[1]

            st.rerun()

        else:

            st.error(
                "❌ Username atau password salah."
            )


    st.markdown("---")

    if st.button(
        "📝 Belum punya akun? Daftar",
        use_container_width=True
    ):

        st.session_state.page = "register"

        st.rerun()


# ------------------------------------------------------------
# HALAMAN AWAL
# ------------------------------------------------------------

if "page" not in st.session_state:

    st.session_state.page = "login"


# ------------------------------------------------------------
# JIKA BELUM LOGIN
# ------------------------------------------------------------

if not st.session_state.logged_in:

    if st.session_state.page == "register":

        register_page()

    else:

        login_page()

    st.stop()
# MEMBACA DATA
DATA_FILE = "Sekolah2.geojson"
UPDATE_INFO_FILE = "last_update.txt"

# Akun pengelola dapat diganti melalui environment variable.
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


@st.cache_data
def load_data():
    sekolah = gpd.read_file(DATA_FILE)
    kecamatan = gpd.read_file("Batas_Kecamatan2.geojson")

    # Pastikan CRS geografis untuk Folium
    if kecamatan.crs is not None:
        kecamatan = kecamatan.to_crs(epsg=4326)

    # Sederhanakan geometri agar Folium tidak kehabisan RAM
    kecamatan["geometry"] = kecamatan.geometry.simplify(
        tolerance=0.001,
        preserve_topology=True
    )

    return sekolah, kecamatan
sekolah, kecamatan = load_data()
# =====================================
# MEMBENTUK JENJANG DARI FIELD KETERANGAN
# =====================================

def tentukan_jenjang(keterangan):
    keterangan = str(keterangan).upper().strip()

    if "SEKOLAH DASAR" in keterangan or "(SD)" in keterangan:
        return "SD"
    elif "SEKOLAH MENENGAH PERTAMA" in keterangan or "(SMP)" in keterangan:
        return "SMP"
    elif "SEKOLAH MENENGAH ATAS" in keterangan or "(SMA)" in keterangan:
        return "SMA"
    elif "SEKOLAH MENENGAH KEJURUAN" in keterangan or "(SMK)" in keterangan:
        return "SMK"
    elif "TAMAN KANAK-KANAK" in keterangan or "(TK)" in keterangan:
        return "TK"
    else:
        return "Lainnya"

if "Keterangan" in sekolah.columns:
    sekolah["Jenjang"] = sekolah["Keterangan"].apply(tentukan_jenjang)
else:
    sekolah["Jenjang"] = "Lainnya"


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


kecamatan["Status_Pelayanan"] = kecamatan[
    "Sekolah_per_1000_Penduduk"
].apply(status_pelayanan)

# SIDEBAR
st.sidebar.title("🎛️ Filter Data")
st.sidebar.success(
    f"👤 Login sebagai: {st.session_state.username}"
)

if st.sidebar.button("🚪 Logout"):

    st.session_state.logged_in = False
    st.session_state.username = ""

    st.session_state.page = "login"

    st.rerun()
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
pilih_jenjang = st.sidebar.multiselect(
    "🎓 Jenjang Pendidikan",
    sorted(sekolah["Jenjang"].dropna().astype(str).unique().tolist()),
    default=sorted(sekolah["Jenjang"].dropna().astype(str).unique().tolist()),
    help="Pilih satu atau beberapa jenjang pendidikan."
)

# =====================================
# FILTER TAMPILAN CHOROPLETH
# =====================================

st.sidebar.markdown("---")
st.sidebar.subheader("🗺️ Tampilan Peta")

tampilkan_choropleth = st.sidebar.checkbox(
    "🎨 Tampilkan Choropleth",
    value=True,
    help="Aktifkan/nonaktifkan warna choropleth pada batas kecamatan."
)

if tampilkan_choropleth:
    variabel_choropleth = st.sidebar.selectbox(
        "📊 Variabel Choropleth",
        ["Jumlah Sekolah", "Sekolah per 1.000 Penduduk"]
    )
else:
    variabel_choropleth = None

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
if pilih_jenjang:
    data_filter = data_filter[
        data_filter["Jenjang"].astype(str).isin(pilih_jenjang)
    ]
  # =====================================
# LOGIN PENGELOLA
# =====================================

if "admin_login" not in st.session_state:
    st.session_state.admin_login = False

st.sidebar.markdown("---")
st.sidebar.subheader("🔐 Akses Pengelola")

if not st.session_state.admin_login:
    username = st.sidebar.text_input("Username", key="admin_username")
    password = st.sidebar.text_input("Password", type="password", key="admin_password")

    if st.sidebar.button("🔑 Login"):
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            st.session_state.admin_login = True
            st.sidebar.success("Login berhasil.")
            st.rerun()
        else:
            st.sidebar.error("Username atau password salah.")
else:
    st.sidebar.success("👤 Login sebagai Pengelola")
    if st.sidebar.button("🚪 Logout"):
        st.session_state.admin_login = False
        st.rerun()

# =====================================
# INFORMASI PEMBARUAN DATA
# =====================================

def get_last_update():
    if os.path.exists(UPDATE_INFO_FILE):
        try:
            return Path(UPDATE_INFO_FILE).read_text(encoding="utf-8").strip()
        except Exception:
            pass
    return "Belum tercatat"

last_update = get_last_update()
st.caption(f"🕐 Data terakhir diperbarui: **{last_update}**")

# =====================================
# UPDATE DATA
# =====================================

st.sidebar.markdown("---")

if st.session_state.admin_login:
    st.sidebar.subheader("📂 Update Data")
    uploaded_file = st.sidebar.file_uploader(
        "Upload Data Sekolah (.xlsx)",
        type=["xlsx"]
    )
else:
    uploaded_file = None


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
        "Bujur",
        "Keterangan"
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

            sekolah_baru["Jenjang"] = sekolah_baru["Keterangan"].apply(
                tentukan_jenjang
            )

            sekolah_baru.to_file(
                DATA_FILE,
                driver="GeoJSON"
            )

            waktu_update = datetime.now().strftime("%d-%m-%Y %H:%M")
            Path(UPDATE_INFO_FILE).write_text(
                waktu_update,
                encoding="utf-8"
            )

            st.success(
                f"✅ Data berhasil diperbarui pada {waktu_update}."
            )

            st.cache_data.clear()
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
# =====================================
# FUNGSI WARNA GRADASI CHOROPLETH
# =====================================

def warna_gradasi(nilai, nilai_min, nilai_max):

    try:
        nilai = float(nilai)
        nilai_min = float(nilai_min)
        nilai_max = float(nilai_max)
    except (TypeError, ValueError):
        return "#E5E7EB"

    # Jika semua nilai sama
    if nilai_max == nilai_min:
        t = 0.5
    else:
        t = (nilai - nilai_min) / (nilai_max - nilai_min)

    # Batasi nilai 0 sampai 1
    t = max(0, min(1, t))

    # Warna awal: biru sangat muda
    r1, g1, b1 = 239, 246, 255

    # Warna akhir: biru tua
    r2, g2, b2 = 30, 58, 138

    # Interpolasi warna
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)

    return f"#{r:02X}{g:02X}{b:02X}"


# =====================================
# PETA
# =====================================
# =====================================
# PETA
# =====================================

st.subheader("🗺️ Peta Sebaran Sekolah")

if data_filter.empty:
    st.warning("⚠️ Tidak ada data sekolah yang sesuai dengan filter.")

    map_center = [
        sekolah.geometry.y.mean(),
        sekolah.geometry.x.mean()
    ]

else:
    map_center = [
        data_filter.geometry.y.mean(),
        data_filter.geometry.x.mean()
    ]


# BUAT PETA TERLEBIH DAHULU
m = folium.Map(
    location=map_center,
    zoom_start=8,
    tiles="OpenStreetMap"
)


# BASEMAP SATELIT
folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri",
    name="Satelit"
).add_to(m)


# ============================================================
# BATAS KECAMATAN — SELALU TAMPIL
# ============================================================

folium.GeoJson(
    kecamatan,
    name="Batas Kecamatan",

    style_function=lambda feature: {
        "fillColor": "transparent",
        "fillOpacity": 0,
        "color": "black",
        "weight": 1.2
    },

    tooltip=folium.GeoJsonTooltip(
        fields=["KECAMATAN"],
        aliases=["Kecamatan:"],
        localize=True
    )

).add_to(m)


# ============================================================
# CHOROPLETH GRADASI
# ============================================================

if tampilkan_choropleth:

    if variabel_choropleth == "Jumlah Sekolah":
        field_choropleth = "Jumlah"
    else:
        field_choropleth = "Sekolah_per_1000_Penduduk"


    nilai_min = kecamatan[field_choropleth].min()
    nilai_max = kecamatan[field_choropleth].max()


    def style_choropleth(feature):

        nilai = feature["properties"].get(
            field_choropleth,
            0
        )

        return {
            "fillColor": warna_gradasi(
                nilai,
                nilai_min,
                nilai_max
            ),

            "fillOpacity": 0.65,

            # Batas menggunakan layer tersendiri
            "color": "transparent",
            "weight": 0
        }


    choropleth_layer = folium.FeatureGroup(
        name="🎨 Choropleth",
        show=True
    )


    folium.GeoJson(
        kecamatan,
        style_function=style_choropleth,

        tooltip=folium.GeoJsonTooltip(
            fields=[
                "KECAMATAN",
                "Jumlah",
                "penduduk",
                "Sekolah_per_1000_Penduduk"
            ],

            aliases=[
                "Kecamatan:",
                "Jumlah Sekolah:",
                "Jumlah Penduduk:",
                "Sekolah / 1.000 Penduduk:"
            ],

            localize=True
        )

    ).add_to(choropleth_layer)


    choropleth_layer.add_to(m)

# Titik Sekolah

for _, row in data_filter.iterrows():

    jenjang = str(row.get("Jenjang", "")).strip().upper()

    if jenjang == "SD":
        warna = "#2E7D32"
    elif jenjang == "SMP":
        warna = "#1565C0"
    elif jenjang == "SMA":
        warna = "#7B1FA2"
    elif jenjang == "SMK":
        warna = "#EF6C00"
    elif jenjang == "TK":
        warna = "#C2185B"
    else:
        warna = "#757575"

    popup_text = f"""
<div style="width:280px">

<h4 style="color:#1976D2;">
🏫 {row.get('Nama','-')}
</h4>

<hr>

<b>NPSN:</b> {row.get('NPSN','-')}<br>

<b>Jenjang:</b> {row.get('Jenjang','-')}<br>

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
    
# ============================================================
# LEGENDA
# ============================================================

legend_html = """
<div style="
position: fixed;
bottom: 30px;
left: 20px;
z-index: 9999;
font-size: 14px;
font-family: Arial;
background: rgba(0,0,0,0.65);
padding: 12px 15px;
border-radius: 8px;
color: white;
box-shadow: 0 2px 8px rgba(0,0,0,0.3);
">

<b>🗂️ LEGENDA SEKOLAH</b><br><br>

🟢 SD<br>
🔵 SMP<br>
🟣 SMA<br>
🟠 SMK<br>
🌸 TK<br>
⚪ Lainnya
"""

if tampilkan_choropleth:

    if variabel_choropleth == "Jumlah Sekolah":

        nilai_min_legend = kecamatan["Jumlah"].min()
        nilai_max_legend = kecamatan["Jumlah"].max()

        legend_html += f"""
        <br>

        <b>🎨 Jumlah Sekolah</b><br>

        <div style="
        width:180px;
        height:15px;
        background: linear-gradient(
            to right,
            #EFF6FF,
            #DBEAFE,
            #BFDBFE,
            #93C5FD,
            #60A5FA,
            #3B82F6,
            #2563EB,
            #1D4ED8,
            #1E3A8A
        );
        border:1px solid white;
        border-radius:3px;
        ">
        </div>

        <div style="
        display:flex;
        justify-content:space-between;
        width:180px;
        font-size:11px;
        ">
            <span>{nilai_min_legend:.0f}</span>
            <span>{nilai_max_legend:.0f}</span>
        </div>

        <span style="font-size:11px;">
        Jumlah sekolah
        </span>
        """

    else:

        nilai_min_legend = kecamatan[
            "Sekolah_per_1000_Penduduk"
        ].min()

        nilai_max_legend = kecamatan[
            "Sekolah_per_1000_Penduduk"
        ].max()

        legend_html += f"""
        <br>

        <b>🎨 Sekolah / 1.000 Penduduk</b><br>

        <div style="
        width:180px;
        height:15px;
        background: linear-gradient(
            to right,
            #EFF6FF,
            #DBEAFE,
            #BFDBFE,
            #93C5FD,
            #60A5FA,
            #3B82F6,
            #2563EB,
            #1D4ED8,
            #1E3A8A
        );
        border:1px solid white;
        border-radius:3px;
        ">
        </div>

        <div style="
        display:flex;
        justify-content:space-between;
        width:180px;
        font-size:11px;
        ">
            <span>{nilai_min_legend:.2f}</span>
            <span>{nilai_max_legend:.2f}</span>
        </div>

        <span style="font-size:11px;">
        Sekolah per 1.000 penduduk
        </span>
        """

legend_html += """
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
            "Status_Pelayanan"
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
from datetime import timedelta
from datetime import date
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session, abort
)

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from bson import ObjectId
from collections import Counter
from datetime import datetime
import secrets


app = Flask(__name__)
app.secret_key = secrets.token_hex(32)


# KONEKSI MONGODB
client = MongoClient(
    "mongodb://127.0.0.1:27017/",
    serverSelectionTimeoutMS=5000
)


# DATABASE
db = client["db_tugas_crud"]


# COLLECTION
mahasiswa = db["mahasiswa"]
barang = db["barang"]
peminjaman = db["peminjaman"]


# ========================================
# HALAMAN DASHBOARD
# ========================================

@app.route("/")
def dashboard():

    # Mengambil data dari MongoDB
    data_mahasiswa = list(mahasiswa.find())
    data_barang = list(barang.find())
    data_peminjaman = list(peminjaman.find())


    # ====================================
    # MENGHITUNG TOTAL DATA
    # ====================================

    total_mahasiswa = len(data_mahasiswa)

    total_barang = len(data_barang)

    total_peminjaman = len(data_peminjaman)

    total_stok = sum(
        item.get("stok_total", 0)
        for item in data_barang
    )


    # ====================================
    # GRAFIK 1 - STOK PER KATEGORI
    # ====================================

    stok_kategori = Counter()

    for item in data_barang:

        kategori = item.get(
            "kategori",
            "Lainnya"
        )

        stok = item.get("stok_total", 0)

        stok_kategori[kategori] += stok


    kategori_labels = list(stok_kategori.keys())

    kategori_data = list(stok_kategori.values())


    # ====================================
    # GRAFIK 2 - KONDISI BARANG
    # ====================================

    total_rusak = sum(
        item.get("rusak", 0)
        for item in data_barang
    )

    total_perawatan = sum(
        item.get("perawatan", 0)
        for item in data_barang
    )

    total_dipinjam = sum(
        item.get("jumlah", 0)
        for item in data_peminjaman
        if item.get("status") == "Dipinjam"
    )

    total_tersedia = (
        total_stok
        - total_rusak
        - total_perawatan
        - total_dipinjam
    )


    kondisi_data = [
        total_tersedia,
        total_dipinjam,
        total_rusak,
        total_perawatan
    ]


     # ====================================
    # GRAFIK 3 - TREN UNIT PEMINJAMAN
    # ====================================

    transaksi_per_tanggal = Counter()

    for item in data_peminjaman:

        tanggal = item.get("tanggal_pinjam")

        jumlah = item.get("jumlah", 0)

        if tanggal:

            transaksi_per_tanggal[tanggal] += jumlah


    # Mengurutkan tanggal
    tanggal_urut = sorted(
        transaksi_per_tanggal.keys()
    )


    # Format tanggal
    tanggal_labels = [
        datetime.strptime(
            tanggal,
            "%Y-%m-%d"
        ).strftime("%d %b")

        for tanggal in tanggal_urut
    ]


    # Jumlah unit barang per tanggal
    transaksi_data = [
        transaksi_per_tanggal[tanggal]
        for tanggal in tanggal_urut
    ]


    # ====================================
    # DATA PEMINJAMAN TERBARU
    # ====================================

    daftar_mahasiswa = {
        item["nim"]: item["nama"]
        for item in data_mahasiswa
    }

    daftar_barang = {
        item["kode"]: item["nama_barang"]
        for item in data_barang
    }


    peminjaman_terbaru = list(
        peminjaman.find().sort([
            ("tanggal_pinjam", -1),
            ("id_pinjam", -1)
        ]).limit(5)
    )


    for item in peminjaman_terbaru:

        item["nama_mahasiswa"] = daftar_mahasiswa.get(
            item.get("nim"),
            "Tidak ditemukan"
        )

        item["nama_barang"] = daftar_barang.get(
            item.get("kode"),
            "Tidak ditemukan"
        )


    # ====================================
    # MENGIRIM DATA KE DASHBOARD
    # ====================================

    return render_template(
        "dashboard.html",

        total_mahasiswa=total_mahasiswa,
        total_barang=total_barang,
        total_stok=total_stok,
        total_peminjaman=total_peminjaman,

        kategori_labels=kategori_labels,
        kategori_data=kategori_data,

        kondisi_data=kondisi_data,

        tanggal_labels=tanggal_labels,
        transaksi_data=transaksi_data,

        peminjaman_terbaru=peminjaman_terbaru
    )


# ========================================
# PENGATURAN DATA MAHASISWA
# ========================================

# Mencegah NIM yang sama tersimpan dua kali
mahasiswa.create_index("nim", unique=True)


# Daftar pilihan jurusan
DAFTAR_JURUSAN = [
    "Teknik Informatika",
    "Sistem Informasi",
    "Rekayasa Perangkat Lunak",
    "Manajemen Informatika"
]


# ========================================
# TOKEN KEAMANAN FORM
# ========================================

def buat_token():

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return session["csrf_token"]


def cek_token():

    token = request.form.get("csrf_token", "")

    token_session = session.get("csrf_token")

    if not token_session or not secrets.compare_digest(
        token, token_session
    ):
        abort(400, "Form tidak valid. Muat ulang halaman.")


# ========================================
# READ - MENAMPILKAN DATA MAHASISWA
# ========================================

@app.route("/mahasiswa")
def data_mahasiswa():

    daftar_mahasiswa = list(
        mahasiswa.find().sort("nim", 1)
    )

    total_mahasiswa = mahasiswa.count_documents({})

    daftar_jurusan = sorted(
        set(DAFTAR_JURUSAN)
        | set(mahasiswa.distinct("jurusan"))
    )

    return render_template(
        "mahasiswa.html",
        mahasiswa=daftar_mahasiswa,
        total_mahasiswa=total_mahasiswa,
        daftar_jurusan=daftar_jurusan,
        csrf_token=buat_token(),
        tahun_sekarang=datetime.now().year
    )


# ========================================
# CREATE - MENAMBAHKAN MAHASISWA
# ========================================

@app.route("/mahasiswa/tambah", methods=["POST"])
def tambah_mahasiswa():

    cek_token()

    nama = request.form.get("nama", "").strip()

    nim = request.form.get("nim", "").strip()

    jurusan = request.form.get("jurusan", "").strip()

    angkatan = request.form.get("angkatan", "").strip()


    # Validasi data kosong
    if not nama or not nim or not jurusan or not angkatan:

        flash(
            "Semua kolom wajib diisi.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    # Validasi NIM
    if not nim.isdecimal() or len(nim) > 20:

        flash(
            "NIM harus berupa angka maksimal 20 digit.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    # Validasi nama dan jurusan
    if len(nama) > 100 or jurusan not in (
        DAFTAR_JURUSAN + mahasiswa.distinct("jurusan")
    ):

        flash(
            "Nama atau jurusan tidak valid.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    # Validasi angkatan
    if (
        not angkatan.isdecimal()
        or len(angkatan) != 4
        or int(angkatan) < 2000
        or int(angkatan) > datetime.now().year
    ):

        flash(
            "Tahun angkatan tidak valid.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    # Menyimpan data ke MongoDB
    try:

        mahasiswa.insert_one({
            "nama": nama,
            "nim": nim,
            "jurusan": jurusan,
            "angkatan": int(angkatan)
        })

        flash(
            "Data mahasiswa berhasil ditambahkan.",
            "success"
        )

    except DuplicateKeyError:

        flash(
            "NIM sudah terdaftar. Gunakan NIM lain.",
            "danger"
        )


    return redirect(url_for("data_mahasiswa"))


# ========================================
# UPDATE - MENGEDIT DATA MAHASISWA
# ========================================

@app.route("/mahasiswa/edit/<id>", methods=["POST"])
def edit_mahasiswa(id):

    cek_token()

    if not ObjectId.is_valid(id):
        abort(404)


    nama = request.form.get("nama", "").strip()

    jurusan = request.form.get("jurusan", "").strip()

    angkatan = request.form.get("angkatan", "").strip()


    # Validasi data
    if not nama or not jurusan or not angkatan:

        flash(
            "Semua kolom wajib diisi.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    if len(nama) > 100 or jurusan not in (
        DAFTAR_JURUSAN + mahasiswa.distinct("jurusan")
    ):

        flash(
            "Nama atau jurusan tidak valid.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    if (
        not angkatan.isdecimal()
        or len(angkatan) != 4
        or int(angkatan) < 2000
        or int(angkatan) > datetime.now().year
    ):

        flash(
            "Tahun angkatan tidak valid.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    # Memperbarui data mahasiswa
    hasil = mahasiswa.update_one(
        {"_id": ObjectId(id)},
        {
            "$set": {
                "nama": nama,
                "jurusan": jurusan,
                "angkatan": int(angkatan)
            }
        }
    )


    if hasil.matched_count == 0:

        flash(
            "Data mahasiswa tidak ditemukan.",
            "danger"
        )

    else:

        flash(
            "Data mahasiswa berhasil diperbarui.",
            "success"
        )


    return redirect(url_for("data_mahasiswa"))


# ========================================
# DELETE - MENGHAPUS DATA MAHASISWA
# ========================================

@app.route("/mahasiswa/hapus/<id>", methods=["POST"])
def hapus_mahasiswa(id):

    cek_token()

    if not ObjectId.is_valid(id):
        abort(404)


    data = mahasiswa.find_one({
        "_id": ObjectId(id)
    })


    if not data:

        flash(
            "Data mahasiswa tidak ditemukan.",
            "danger"
        )

        return redirect(url_for("data_mahasiswa"))


    # Mengecek riwayat peminjaman
    riwayat = peminjaman.find_one({
        "nim": data["nim"]
    })


    if riwayat:

        flash(
            "Mahasiswa tidak dapat dihapus karena "
            "memiliki riwayat peminjaman.",
            "warning"
        )

        return redirect(url_for("data_mahasiswa"))


    # Menghapus mahasiswa
    mahasiswa.delete_one({
        "_id": ObjectId(id)
    })


    flash(
        "Data mahasiswa berhasil dihapus.",
        "success"
    )


    return redirect(url_for("data_mahasiswa"))



# ========================================
# PENGATURAN DATA BARANG
# ========================================

barang.create_index("kode", unique=True)


DAFTAR_KATEGORI = [
    "Komputasi",
    "Jaringan",
    "Multimedia",
    "Elektronika",
    "Presentasi"
]


# PENGELOMPOKAN 30 ATRIBUT BARANG

GRUP_BARANG = {

    "Informasi Barang": [
        ("kode", "Kode Barang", "text"),
        ("nama_barang", "Nama Barang", "text"),
        ("kategori", "Kategori", "kategori"),
        ("merek", "Merek", "text"),
        ("model", "Model", "text"),
        ("satuan", "Satuan", "text")
    ],

    "Informasi Stok": [
        ("stok_total", "Stok Total", "number"),
        ("rusak", "Jumlah Rusak", "number"),
        ("perawatan", "Dalam Perawatan", "number"),
        ("stok_minimum", "Stok Minimum", "number")
    ],

    "Informasi Pengadaan": [
        ("harga_satuan", "Harga Satuan (Rp)", "number"),
        ("tanggal_pengadaan", "Tanggal Pengadaan", "date"),
        ("tahun_anggaran", "Tahun Anggaran", "number"),
        ("sumber_dana", "Sumber Dana", "text"),
        ("pemasok", "Pemasok", "text"),
        ("nomor_faktur", "Nomor Faktur", "text"),
        ("garansi_bulan", "Garansi (Bulan)", "number"),
        ("umur_manfaat_tahun", "Umur Manfaat (Tahun)", "number")
    ],

    "Lokasi Penyimpanan": [
        ("gedung", "Gedung", "text"),
        ("lantai", "Lantai", "number"),
        ("ruang", "Ruangan", "text"),
        ("rak", "Rak", "text"),
        ("penanggung_jawab", "Penanggung Jawab", "text")
    ],

    "Ketentuan Peminjaman": [
        ("batas_pinjam_hari", "Batas Pinjam (Hari)", "number"),
        ("maks_unit_per_peminjam", "Maksimal Unit", "number"),
        ("boleh_dibawa_pulang", "Boleh Dibawa Pulang", "pilihan")
    ],

    "Pemeriksaan dan Perawatan": [
        ("terakhir_diperiksa", "Terakhir Diperiksa", "date"),
        ("jadwal_pemeriksaan", "Jadwal Pemeriksaan", "date"),
        ("interval_servis_bulan", "Interval Servis (Bulan)", "number"),
        ("catatan", "Catatan", "textarea")
    ]
}

# ========================================
# MENGHITUNG STOK DIPINJAM
# ========================================

def hitung_dipinjam(kode):

    transaksi = peminjaman.find({
        "kode": kode,
        "status": "Dipinjam"
    })

    return sum(
        item.get("jumlah", 0)
        for item in transaksi
    )


# ========================================
# MENGHITUNG STOK TERSEDIA
# ========================================

def hitung_stok_tersedia(data):

    total = data.get("stok_total", 0)

    rusak = data.get("rusak", 0)

    perawatan = data.get("perawatan", 0)

    dipinjam = hitung_dipinjam(data["kode"])

    return total - rusak - perawatan - dipinjam


# ========================================
# VALIDASI FORM BARANG
# ========================================

def ambil_form_barang(kode_lama=None):

    data = {}

    for kelompok in GRUP_BARANG.values():

        for field, label, tipe in kelompok:

            nilai = request.form.get(field, "").strip()

            if field == "kode" and kode_lama is not None:
                nilai = kode_lama

            if not nilai and field != "catatan":
                raise ValueError(
                    f"{label} wajib diisi."
                )

            if len(nilai) > 500:
                raise ValueError(
                    f"{label} terlalu panjang."
                )


            # Validasi angka
            if tipe == "number":

                if not nilai.isdecimal() or len(nilai) > 12:

                    raise ValueError(
                        f"{label} harus berupa angka positif atau nol."
                    )

                nilai = int(nilai)


            # Validasi tanggal
            elif tipe == "date":

                try:

                    nilai = date.fromisoformat(nilai).isoformat()

                except ValueError:

                    raise ValueError(
                        f"{label} tidak valid."
                    )


            data[field] = nilai


    # Validasi kategori
    if data["kategori"] not in DAFTAR_KATEGORI:

        raise ValueError("Kategori barang tidak valid.")


    # Validasi pilihan
    if data["boleh_dibawa_pulang"] not in ["Ya", "Tidak"]:

        raise ValueError("Pilihan peminjaman tidak valid.")


    # Validasi stok
    dipinjam = hitung_dipinjam(data["kode"])

    total_tidak_tersedia = (
        data["rusak"]
        + data["perawatan"]
        + dipinjam
    )

    if total_tidak_tersedia > data["stok_total"]:

        raise ValueError(
            "Stok total tidak mencukupi karena terdapat barang "
            "rusak, dalam perawatan, atau sedang dipinjam."
        )


    # Validasi ketentuan peminjaman
    if data["batas_pinjam_hari"] < 1:

        raise ValueError(
            "Batas peminjaman minimal satu hari."
        )


    if data["maks_unit_per_peminjam"] < 1:

        raise ValueError(
            "Maksimal unit peminjaman minimal satu."
        )


    # Validasi tanggal pemeriksaan
    if data["terakhir_diperiksa"] < data["tanggal_pengadaan"]:

        raise ValueError(
            "Tanggal pemeriksaan tidak boleh sebelum pengadaan."
        )


    if data["jadwal_pemeriksaan"] < data["terakhir_diperiksa"]:

        raise ValueError(
            "Jadwal pemeriksaan tidak boleh sebelum pemeriksaan terakhir."
        )


    return data


# ========================================
# READ - MENAMPILKAN DATA BARANG
# ========================================

@app.route("/barang")
def data_barang():

    daftar_barang = list(
        barang.find().sort("kode", 1)
    )


    # Menghitung peminjaman aktif
    jumlah_dipinjam = Counter()

    for transaksi in peminjaman.find({
        "status": "Dipinjam"
    }):

        jumlah_dipinjam[transaksi["kode"]] += (
            transaksi.get("jumlah", 0)
        )


    total_stok = 0
    total_tersedia = 0
    total_dipinjam = 0


    for item in daftar_barang:

        # Mengubah ObjectId menjadi string
        item["_id"] = str(item["_id"])


        # Menghitung stok
        item["dipinjam"] = jumlah_dipinjam[item["kode"]]

        item["tersedia"] = (
            item.get("stok_total", 0)
            - item.get("rusak", 0)
            - item.get("perawatan", 0)
            - item["dipinjam"]
        )


        # Menentukan status stok
        if item["tersedia"] <= 0:

            item["status_stok"] = "Habis"

        elif item["tersedia"] <= item.get("stok_minimum", 0):

            item["status_stok"] = "Menipis"

        else:

            item["status_stok"] = "Tersedia"


        total_stok += item.get("stok_total", 0)

        total_tersedia += item["tersedia"]

        total_dipinjam += item["dipinjam"]


    return render_template(
        "barang.html",

        barang=daftar_barang,

        total_barang=len(daftar_barang),

        total_stok=total_stok,

        total_tersedia=total_tersedia,

        total_dipinjam=total_dipinjam,

        daftar_kategori=DAFTAR_KATEGORI,

        grup_barang=GRUP_BARANG,

        csrf_token=buat_token()
    )

# ========================================
# CREATE - MENAMBAHKAN BARANG
# ========================================

@app.route("/barang/tambah", methods=["POST"])
def tambah_barang():

    cek_token()

    try:

        data = ambil_form_barang()

        barang.insert_one(data)

        flash(
            "Data barang berhasil ditambahkan.",
            "success"
        )

    except DuplicateKeyError:

        flash(
            "Kode barang sudah digunakan.",
            "danger"
        )

    except ValueError as error:

        flash(str(error), "warning")


    return redirect(url_for("data_barang"))

# ========================================
# UPDATE - MENGEDIT DATA BARANG
# ========================================

@app.route("/barang/edit/<id>", methods=["POST"])
def edit_barang(id):

    cek_token()

    if not ObjectId.is_valid(id):
        abort(404)


    data_lama = barang.find_one({
        "_id": ObjectId(id)
    })


    if not data_lama:

        flash(
            "Data barang tidak ditemukan.",
            "danger"
        )

        return redirect(url_for("data_barang"))


    try:

        data_baru = ambil_form_barang(
            kode_lama=data_lama["kode"]
        )


        barang.update_one(
            {"_id": ObjectId(id)},
            {
                "$set": data_baru
            }
        )


        flash(
            "Data barang berhasil diperbarui.",
            "success"
        )

    except ValueError as error:

        flash(str(error), "warning")


    return redirect(url_for("data_barang"))


# ========================================
# DELETE - MENGHAPUS DATA BARANG
# ========================================

@app.route("/barang/hapus/<id>", methods=["POST"])
def hapus_barang(id):

    cek_token()

    if not ObjectId.is_valid(id):
        abort(404)


    data = barang.find_one({
        "_id": ObjectId(id)
    })


    if not data:

        flash(
            "Data barang tidak ditemukan.",
            "danger"
        )

        return redirect(url_for("data_barang"))


    # Mengecek riwayat peminjaman
    riwayat = peminjaman.find_one({
        "kode": data["kode"]
    })


    if riwayat:

        flash(
            "Barang tidak dapat dihapus karena "
            "memiliki riwayat peminjaman.",
            "warning"
        )

        return redirect(url_for("data_barang"))


    # Menghapus barang
    barang.delete_one({
        "_id": ObjectId(id)
    })


    flash(
        "Data barang berhasil dihapus.",
        "success"
    )


    return redirect(url_for("data_barang"))


# ========================================
# PENGATURAN PEMINJAMAN
# ========================================

peminjaman.create_index("id_pinjam", unique=True)


# ========================================
# MEMBUAT ID PEMINJAMAN OTOMATIS
# ========================================

def buat_id_peminjaman():

    nomor_terakhir = 0

    for data in peminjaman.find({}, {"id_pinjam": 1}):

        kode = data.get("id_pinjam", "")

        if kode.startswith("P") and kode[1:].isdigit():

            nomor = int(kode[1:])

            nomor_terakhir = max(
                nomor_terakhir,
                nomor
            )

    return f"P{nomor_terakhir + 1:03d}"


# ========================================
# VALIDASI DATA PEMINJAMAN
# ========================================

def validasi_peminjaman(id_lama=None):

    nim = request.form.get("nim", "").strip()

    kode = request.form.get("kode", "").strip()

    jumlah = request.form.get("jumlah", "").strip()

    tanggal_pinjam = request.form.get(
        "tanggal_pinjam", ""
    ).strip()


    # Validasi data kosong
    if not nim or not kode or not jumlah or not tanggal_pinjam:

        raise ValueError(
            "Semua kolom wajib diisi."
        )


    # Mengecek mahasiswa
    data_mahasiswa = mahasiswa.find_one({
        "nim": nim
    })

    if not data_mahasiswa:

        raise ValueError(
            "Mahasiswa tidak ditemukan."
        )


    # Mengecek barang
    data_barang = barang.find_one({
        "kode": kode
    })

    if not data_barang:

        raise ValueError(
            "Barang tidak ditemukan."
        )


    # Validasi jumlah
    if (
        not jumlah.isdecimal()
        or len(jumlah) > 12
        or int(jumlah) < 1
    ):

        raise ValueError(
            "Jumlah peminjaman minimal satu unit."
        )


    jumlah = int(jumlah)


    # Validasi tanggal
    try:

        tanggal = date.fromisoformat(tanggal_pinjam)

    except ValueError:

        raise ValueError(
            "Tanggal peminjaman tidak valid."
        )


    if tanggal > date.today():

        raise ValueError(
            "Tanggal peminjaman tidak boleh melebihi hari ini."
        )


    # Menghitung transaksi aktif
    query = {
        "kode": kode,
        "status": "Dipinjam"
    }


    # Saat mengedit, transaksi lama tidak dihitung
    if id_lama is not None:

        query["_id"] = {
            "$ne": ObjectId(id_lama)
        }


    transaksi_aktif = list(
        peminjaman.find(query)
    )


    total_dipinjam = sum(
        item.get("jumlah", 0)
        for item in transaksi_aktif
    )


    # Menghitung stok tersedia
    stok_tersedia = (
        data_barang.get("stok_total", 0)
        - data_barang.get("rusak", 0)
        - data_barang.get("perawatan", 0)
        - total_dipinjam
    )


    if jumlah > stok_tersedia:

        raise ValueError(
            f"Stok tidak mencukupi. "
            f"Stok tersedia {stok_tersedia} unit."
        )


    # Mengecek batas maksimal per mahasiswa
    maksimal = data_barang.get(
        "maks_unit_per_peminjam", 5
    )


    sudah_dipinjam = sum(
        item.get("jumlah", 0)
        for item in transaksi_aktif
        if item.get("nim") == nim
    )


    if jumlah + sudah_dipinjam > maksimal:

        raise ValueError(
            f"Maksimal peminjaman barang ini "
            f"adalah {maksimal} unit per mahasiswa."
        )


    # Menghitung batas pengembalian
    batas_hari = data_barang.get(
        "batas_pinjam_hari", 7
    )


    try:

        jatuh_tempo = tanggal + timedelta(
            days=batas_hari
        )

    except OverflowError:

        raise ValueError(
            "Ketentuan batas hari peminjaman tidak valid."
        )


    return {
        "nim": nim,
        "kode": kode,
        "jumlah": jumlah,
        "tanggal_pinjam": tanggal.isoformat(),
        "jatuh_tempo": jatuh_tempo.isoformat()
    }


# ========================================
# READ - MENAMPILKAN DATA PEMINJAMAN
# ========================================

@app.route("/peminjaman")
def data_peminjaman():

    daftar_mahasiswa = list(
        mahasiswa.find().sort("nama", 1)
    )

    daftar_barang = list(
        barang.find().sort("nama_barang", 1)
    )

    daftar_peminjaman = list(
        peminjaman.find().sort([
            ("tanggal_pinjam", -1),
            ("id_pinjam", -1)
        ])
    )


    # Membuat referensi mahasiswa
    referensi_mahasiswa = {

        item["nim"]: item["nama"]

        for item in daftar_mahasiswa
    }


    # Membuat referensi barang
    referensi_barang = {

        item["kode"]: item

        for item in daftar_barang
    }


    total_peminjaman = len(daftar_peminjaman)

    total_dipinjam = 0

    total_dikembalikan = 0

    total_terlambat = 0


    # Menambahkan informasi setiap transaksi

    for item in daftar_peminjaman:

        item["_id"] = str(item["_id"])


        item["nama_mahasiswa"] = referensi_mahasiswa.get(
            item.get("nim"),
            "Tidak ditemukan"
        )


        data_alat = referensi_barang.get(
            item.get("kode"),
            {}
        )


        item["nama_barang"] = data_alat.get(
            "nama_barang",
            "Tidak ditemukan"
        )


        # Menghitung jatuh tempo data lama
        if not item.get("jatuh_tempo"):

            tanggal = date.fromisoformat(
                item["tanggal_pinjam"]
            )

            batas = data_alat.get(
                "batas_pinjam_hari", 7
            )

            item["jatuh_tempo"] = (
                tanggal + timedelta(days=batas)
            ).isoformat()


        # Mengecek keterlambatan
        item["terlambat"] = False


        if item["status"] == "Dipinjam":

            total_dipinjam += 1

            if date.fromisoformat(
                item["jatuh_tempo"]
            ) < date.today():

                item["terlambat"] = True

                total_terlambat += 1


        elif item["status"] == "Dikembalikan":

            total_dikembalikan += 1


    # Menghitung stok setiap barang
    for item in daftar_barang:

        item["tersedia"] = hitung_stok_tersedia(item)


    return render_template(
        "peminjaman.html",

        peminjaman=daftar_peminjaman,

        mahasiswa=daftar_mahasiswa,

        barang=daftar_barang,

        total_peminjaman=total_peminjaman,

        total_dipinjam=total_dipinjam,

        total_dikembalikan=total_dikembalikan,

        total_terlambat=total_terlambat,

        hari_ini=date.today().isoformat(),

        csrf_token=buat_token()
    )



# ========================================
# CREATE - TAMBAH PEMINJAMAN
# ========================================

@app.route("/peminjaman/tambah", methods=["POST"])
def tambah_peminjaman():

    cek_token()

    try:

        data = validasi_peminjaman()


        data["id_pinjam"] = buat_id_peminjaman()

        data["status"] = "Dipinjam"

        data["tanggal_kembali"] = None


        peminjaman.insert_one(data)


        flash(
            "Peminjaman berhasil ditambahkan.",
            "success"
        )


    except ValueError as error:

        flash(str(error), "warning")


    except DuplicateKeyError:

        flash(
            "ID peminjaman sudah digunakan. Silakan coba kembali.",
            "danger"
        )


    return redirect(url_for("data_peminjaman"))



# ========================================
# UPDATE - EDIT PEMINJAMAN
# ========================================

@app.route("/peminjaman/edit/<id>", methods=["POST"])
def edit_peminjaman(id):

    cek_token()

    if not ObjectId.is_valid(id):
        abort(404)


    data_lama = peminjaman.find_one({
        "_id": ObjectId(id)
    })


    if not data_lama:

        flash(
            "Data peminjaman tidak ditemukan.",
            "danger"
        )

        return redirect(url_for("data_peminjaman"))


    if data_lama["status"] == "Dikembalikan":

        flash(
            "Transaksi yang sudah dikembalikan "
            "tidak dapat diedit.",
            "warning"
        )

        return redirect(url_for("data_peminjaman"))


    try:

        data_baru = validasi_peminjaman(
            id_lama=id
        )


        hasil = peminjaman.update_one(
            {
                "_id": ObjectId(id),
                "status": "Dipinjam"
            },
            {
                "$set": data_baru
            }
        )


        if hasil.matched_count == 0:

            flash(
                "Transaksi sudah tidak aktif.",
                "warning"
            )

        else:

            flash(
                "Data peminjaman berhasil diperbarui.",
                "success"
            )


    except ValueError as error:

        flash(str(error), "warning")


    return redirect(url_for("data_peminjaman"))


# ========================================
# PENGEMBALIAN BARANG
# ========================================

@app.route("/peminjaman/kembali/<id>", methods=["POST"])
def kembalikan_barang(id):

    cek_token()

    if not ObjectId.is_valid(id):
        abort(404)


    hasil = peminjaman.update_one(
        {
            "_id": ObjectId(id),
            "status": "Dipinjam"
        },
        {
            "$set": {
                "status": "Dikembalikan",
                "tanggal_kembali": date.today().isoformat()
            }
        }
    )


    if hasil.matched_count == 0:

        flash(
            "Transaksi tidak ditemukan atau "
            "barang sudah dikembalikan.",
            "warning"
        )


    else:

        flash(
            "Barang berhasil dikembalikan. "
            "Stok tersedia telah diperbarui.",
            "success"
        )


    return redirect(url_for("data_peminjaman"))


# ========================================
# DELETE - HAPUS PEMINJAMAN
# ========================================

@app.route("/peminjaman/hapus/<id>", methods=["POST"])
def hapus_peminjaman(id):

    cek_token()

    if not ObjectId.is_valid(id):
        abort(404)


    hasil = peminjaman.delete_one({
        "_id": ObjectId(id)
    })


    if hasil.deleted_count == 0:

        flash(
            "Data peminjaman tidak ditemukan.",
            "danger"
        )


    else:

        flash(
            "Data peminjaman berhasil dihapus.",
            "success"
        )


    return redirect(url_for("data_peminjaman"))


# ========================================
# MENJALANKAN FLASK
# ========================================

if __name__ == "__main__":
    app.run(debug=True)
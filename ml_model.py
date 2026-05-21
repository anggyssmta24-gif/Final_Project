import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import LabelEncoder

# ============================================================
#  MAPPING NILAI KRITERIA
# ============================================================
MAPPING_JARAK     = {'Dekat': 3, 'Sedang': 2, 'Jauh': 1}
MAPPING_FASILITAS = {'Lengkap': 3, 'Cukup': 2, 'Kurang': 1}
MAPPING_REPUTASI  = {'Sangat Baik': 3, 'Baik': 2, 'Cukup': 1}


def prediksi(mysql, jurusan, jarak, fasilitas, reputasi):
    """
    Merekomendasikan tempat PKL menggunakan metode KNN.
    KNN mencari tempat PKL yang paling 'mirip' dengan
    preferensi user berdasarkan jarak, fasilitas, dan reputasi.
    """
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT nama_pkl, jarak, fasilitas, reputasi
            FROM tempat_pkl
            WHERE jurusan = %s
        """, (jurusan,))
        data = cur.fetchall()
        cur.close()

        # Jika tidak ada data untuk jurusan tersebut
        if len(data) == 0:
            return None, "Belum ada data tempat PKL untuk jurusan ini."

        # Jika data terlalu sedikit, gunakan rekomendasi SAW 
        if len(data) < 3:
            return None, "Data tempat PKL untuk jurusan ini masih terlalu sedikit (minimal 3)."

        # Buat DataFrame
        df = pd.DataFrame(data, columns=['nama_pkl', 'jarak', 'fasilitas', 'reputasi'])

        # Konversi kategori ke angka
        df['jarak']     = df['jarak'].map(MAPPING_JARAK)
        df['fasilitas'] = df['fasilitas'].map(MAPPING_FASILITAS)
        df['reputasi']  = df['reputasi'].map(MAPPING_REPUTASI)

        # Hapus baris yang nilainya tidak dikenali (NaN)
        df = df.dropna()

        if len(df) == 0:
            return None, "Data tidak valid, silakan periksa database."

        # Fitur (X) dan label (y)
        X = df[['jarak', 'fasilitas', 'reputasi']].values
        y = df['nama_pkl'].values

        # Tentukan jumlah tetangga (K)
        # K tidak boleh lebih besar dari jumlah data
        k = min(3, len(df))

        # Latih model KNN
        model = KNeighborsClassifier(n_neighbors=k)
        model.fit(X, y)

        # Input dari user
        input_user = [[
            MAPPING_JARAK.get(jarak, 1),
            MAPPING_FASILITAS.get(fasilitas, 1),
            MAPPING_REPUTASI.get(reputasi, 1)
        ]]

        # Prediksi
        hasil = model.predict(input_user)
        return hasil[0], None

    except Exception as e:
        return None, f"Terjadi kesalahan: {str(e)}"

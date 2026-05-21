from flask import Flask, render_template, request, redirect, url_for, flash
from flask_mysqldb import MySQL
from ml_model import prediksi

app = Flask(__name__)
app.secret_key = 'spk_pkl_secret_key'

# ============================================================
#  KONFIGURASI DATABASE
# ============================================================
app.config['MYSQL_HOST']     = 'localhost'
app.config['MYSQL_USER']     = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB']       = 'spk_pkl_baru'

mysql = MySQL(app)

# ============================================================
#  MAPPING NILAI KRITERIA (untuk kalkulasi SAW)
# ============================================================
MAPPING_JARAK     = {'Dekat': 3, 'Sedang': 2, 'Jauh': 1}
MAPPING_FASILITAS = {'Lengkap': 3, 'Cukup': 2, 'Kurang': 1}
MAPPING_REPUTASI  = {'Sangat Baik': 3, 'Baik': 2, 'Cukup': 1}

BOBOT_JARAK     = 0.20
BOBOT_FASILITAS = 0.30
BOBOT_REPUTASI  = 0.50


# ============================================================
#  HOME / DASHBOARD
# ============================================================
@app.route('/')
def home():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM tempat_pkl")
    total_pkl = cur.fetchone()[0]
    cur.close()
    return render_template('index.html', total_pkl=total_pkl)


# ============================================================
#  TAMBAH DATA TEMPAT PKL
# ============================================================
@app.route('/tempat_pkl', methods=['GET', 'POST'])
def tempat_pkl():
    if request.method == 'POST':
        nama_pkl   = request.form['nama_pkl'].strip()
        jurusan    = request.form['jurusan']
        lokasi_pkl = request.form['lokasi_pkl'].strip()
        jarak      = request.form['jarak']
        fasilitas  = request.form['fasilitas']
        reputasi   = request.form['reputasi']

        if not nama_pkl or not lokasi_pkl:
            flash('Nama dan lokasi PKL tidak boleh kosong!', 'error')
            return redirect(url_for('tempat_pkl'))

        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO tempat_pkl (nama_pkl, jurusan, lokasi_pkl, jarak, fasilitas, reputasi)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (nama_pkl, jurusan, lokasi_pkl, jarak, fasilitas, reputasi))
        mysql.connection.commit()
        cur.close()

        flash('Data tempat PKL berhasil ditambahkan!', 'success')
        return redirect(url_for('list_tempat_pkl'))

    return render_template('tempat_pkl.html')


# ============================================================
#  LIST DATA TEMPAT PKL
# ============================================================
@app.route('/list_tempat_pkl')
def list_tempat_pkl():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_pkl, nama_pkl, jurusan, lokasi_pkl, jarak, fasilitas, reputasi
        FROM tempat_pkl
        ORDER BY id_pkl ASC
    """)
    data = cur.fetchall()
    cur.close()
    return render_template('list_tempat_pkl.html', data=data)


# ============================================================
#  EDIT DATA TEMPAT PKL
# ============================================================
@app.route('/edit_tempat_pkl/<int:id>', methods=['GET', 'POST'])
def edit_tempat_pkl(id):
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        nama_pkl   = request.form['nama_pkl'].strip()
        jurusan    = request.form['jurusan']
        lokasi_pkl = request.form['lokasi_pkl'].strip()
        jarak      = request.form['jarak']
        fasilitas  = request.form['fasilitas']
        reputasi   = request.form['reputasi']

        cur.execute("""
            UPDATE tempat_pkl
            SET nama_pkl=%s, jurusan=%s, lokasi_pkl=%s, jarak=%s, fasilitas=%s, reputasi=%s
            WHERE id_pkl=%s
        """, (nama_pkl, jurusan, lokasi_pkl, jarak, fasilitas, reputasi, id))
        mysql.connection.commit()
        cur.close()

        flash('Data berhasil diperbarui!', 'success')
        return redirect(url_for('list_tempat_pkl'))

    # GET - ambil data yang akan diedit
    cur.execute("""
        SELECT id_pkl, nama_pkl, jurusan, lokasi_pkl, jarak, fasilitas, reputasi
        FROM tempat_pkl WHERE id_pkl = %s
    """, (id,))
    data = cur.fetchone()
    cur.close()

    if data is None:
        flash('Data tidak ditemukan!', 'error')
        return redirect(url_for('list_tempat_pkl'))

    return render_template('edit_tempat_pkl.html', data=data)


# ============================================================
#  HAPUS DATA TEMPAT PKL (pakai POST agar lebih aman)
# ============================================================
@app.route('/hapus_tempat_pkl/<int:id>', methods=['POST'])
def hapus_tempat_pkl(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM tempat_pkl WHERE id_pkl = %s", (id,))
    mysql.connection.commit()
    cur.close()

    flash('Data berhasil dihapus!', 'success')
    return redirect(url_for('list_tempat_pkl'))


# ============================================================
#  HASIL RANKING SAW
# ============================================================
@app.route('/hasil')
def hasil():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_pkl, nama_pkl, jurusan, lokasi_pkl, jarak, fasilitas, reputasi
        FROM tempat_pkl
    """)
    data = cur.fetchall()
    cur.close()

    hasil_perhitungan = []

    for row in data:
        id_pkl    = row[0]
        nama_pkl  = row[1]
        jurusan   = row[2]
        lokasi    = row[3]
        jarak     = row[4]
        fasilitas = row[5]
        reputasi  = row[6]

        # Konversi nilai kriteria ke angka
        nilai_jarak     = MAPPING_JARAK.get(jarak, 1)
        nilai_fasilitas = MAPPING_FASILITAS.get(fasilitas, 1)
        nilai_reputasi  = MAPPING_REPUTASI.get(reputasi, 1)

        # Normalisasi SAW (dibagi nilai maksimum = 3)
        norm_jarak     = nilai_jarak / 3
        norm_fasilitas = nilai_fasilitas / 3
        norm_reputasi  = nilai_reputasi / 3

        # Nilai akhir SAW = jumlah (bobot × nilai normalisasi)
        nilai_akhir = (
            (BOBOT_JARAK     * norm_jarak) +
            (BOBOT_FASILITAS * norm_fasilitas) +
            (BOBOT_REPUTASI  * norm_reputasi)
        )

        hasil_perhitungan.append({
            'nama_pkl' : nama_pkl,
            'jurusan'  : jurusan,
            'lokasi'   : lokasi,
            'jarak'    : jarak,
            'fasilitas': fasilitas,
            'reputasi' : reputasi,
            'nilai'    : round(nilai_akhir, 3)
        })

    # Urutkan dari nilai tertinggi
    hasil_perhitungan.sort(key=lambda x: x['nilai'], reverse=True)

    return render_template('hasil.html', hasil=hasil_perhitungan)


# ============================================================
#  KRITERIA
# ============================================================
@app.route('/kriteria')
def kriteria():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM kriteria")
    data_kriteria = cur.fetchall()
    cur.close()
    return render_template('kriteria.html', kriteria=data_kriteria)


# ============================================================
#  PENILAIAN
# ============================================================
@app.route('/penilaian')
def penilaian():
    data_penilaian = [
        {'kriteria': 'Jarak',     'keterangan': 'Dekat',      'nilai': 3},
        {'kriteria': 'Jarak',     'keterangan': 'Sedang',     'nilai': 2},
        {'kriteria': 'Jarak',     'keterangan': 'Jauh',       'nilai': 1},
        {'kriteria': 'Fasilitas', 'keterangan': 'Lengkap',    'nilai': 3},
        {'kriteria': 'Fasilitas', 'keterangan': 'Cukup',      'nilai': 2},
        {'kriteria': 'Fasilitas', 'keterangan': 'Kurang',     'nilai': 1},
        {'kriteria': 'Reputasi',  'keterangan': 'Sangat Baik','nilai': 3},
        {'kriteria': 'Reputasi',  'keterangan': 'Baik',       'nilai': 2},
        {'kriteria': 'Reputasi',  'keterangan': 'Cukup',      'nilai': 1},
    ]
    return render_template('penilaian.html', penilaian=data_penilaian)


# ============================================================
#  EVALUASI / STATISTIK
# ============================================================
@app.route('/evaluasi')
def evaluasi():
    cur = mysql.connection.cursor()

    cur.execute("SELECT COUNT(*) FROM tempat_pkl")
    total_pkl = cur.fetchone()[0]

    cur.execute("SELECT jarak, COUNT(*) FROM tempat_pkl GROUP BY jarak")
    data_jarak = cur.fetchall()

    cur.execute("SELECT fasilitas, COUNT(*) FROM tempat_pkl GROUP BY fasilitas")
    data_fasilitas = cur.fetchall()

    cur.execute("SELECT reputasi, COUNT(*) FROM tempat_pkl GROUP BY reputasi")
    data_reputasi = cur.fetchall()

    cur.execute("SELECT jurusan, COUNT(*) FROM tempat_pkl GROUP BY jurusan")
    data_jurusan = cur.fetchall()

    cur.close()

    return render_template('evaluasi.html',
        total_pkl      = total_pkl,
        data_jarak     = data_jarak,
        data_fasilitas = data_fasilitas,
        data_reputasi  = data_reputasi,
        data_jurusan   = data_jurusan
    )


# ============================================================
#  PREDIKSI ML
# ============================================================
@app.route('/prediksi', methods=['GET', 'POST'])
def prediksi_pkl():
    hasil_prediksi = None
    pesan_error    = None

    if request.method == 'POST':
        jurusan   = request.form['jurusan']
        jarak     = request.form['jarak']
        fasilitas = request.form['fasilitas']
        reputasi  = request.form['reputasi']

        hasil_prediksi, pesan_error = prediksi(mysql, jurusan, jarak, fasilitas, reputasi)

    return render_template('prediksi.html',
        hasil       = hasil_prediksi,
        pesan_error = pesan_error
    )


# ============================================================
#  RUN APP
# ============================================================
if __name__ == '__main__':
    app.run(debug=True, port=5000)

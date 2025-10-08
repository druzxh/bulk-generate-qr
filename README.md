# QR Code Generator API

API untuk membaca file Excel dan generate QR code dari data PNS (Pegawai Negeri Sipil).

## Features

- Upload dan parse file Excel
- Generate QR code individual
- Generate QR code bulk dari file Excel
- Download QR codes sebagai ZIP file
- API documentation dengan Swagger UI
- Support format PNG dan JPEG

## Setup Virtual Environment (Mac)

Disarankan untuk menggunakan Python virtual environment untuk mengisolasi dependencies project. Berikut langkah-langkahnya:

### 1. Buat Virtual Environment
```bash
python3 -m venv venv
```

### 2. Aktifkan Virtual Environment
```bash
source venv/bin/activate
```

### 3. Upgrade pip (Optional)
```bash
pip install --upgrade pip
```

### 4. Deaktivasi Virtual Environment (Setelah selesai)
```bash
deactivate
```

**Note:** Setelah mengaktifkan virtual environment, prompt terminal akan berubah menunjukkan nama environment (venv).

## Installation

**Pastikan virtual environment sudah diaktifkan terlebih dahulu (lihat section di atas).**

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python main.py
```

Atau menggunakan uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### 1. Root Endpoint
- **GET** `/`
- Menampilkan informasi API

### 2. Upload Excel
- **POST** `/upload-excel`
- Upload file Excel dan preview data
- Expected columns: `NIP BARU`, `NAMA`, `PNS ID`, `LINK`

### 3. Generate Single QR Code
- **POST** `/generate-qr`
- Generate QR code untuk satu data
- Parameters:
  - `nip_baru`: NIP Baru
  - `nama`: Nama
  - `pns_id`: PNS ID
  - `link`: Link
  - `size`: Ukuran QR code (optional, default: 10)
  - `border`: Border QR code (optional, default: 4)
  - `format`: Format output PNG/JPEG (optional, default: PNG)

### 4. Generate Bulk QR Codes
- **POST** `/generate-bulk-qr`
- Generate QR code untuk semua data dalam Excel file
- Return sebagai ZIP file
- Parameters:
  - `file`: Excel file
  - `size`: Ukuran QR code (optional, default: 10)
  - `border`: Border QR code (optional, default: 4)
  - `format`: Format output PNG/JPEG (optional, default: PNG)

### 5. Health Check
- **GET** `/health`
- Health check endpoint

## Excel File Format

File Excel harus memiliki kolom berikut:
- `NIP BARU`: NIP Baru pegawai
- `NAMA`: Nama pegawai
- `PNS ID`: ID PNS
- `LINK`: Link terkait

## QR Code Data Format

QR code akan berisi data dalam format JSON:
```json
{
  "NIP_BARU": "123456789",
  "NAMA": "John Doe",
  "PNS_ID": "PNS001",
  "LINK": "https://example.com"
}
```

## API Documentation

Setelah menjalankan aplikasi, dokumentasi API dapat diakses di:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## File Structure

```
generate-qr/
├── main.py              # Main application file
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── uploads/            # Directory for uploaded files
├── qr_codes/           # Directory for generated QR codes
└── temp/               # Temporary directory
```

## Example Usage

### Using curl to upload Excel file:
```bash
curl -X POST "http://localhost:8000/upload-excel" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_excel_file.xlsx"
```

### Generate single QR code:
```bash
curl -X POST "http://localhost:8000/generate-qr" \
     -H "accept: application/json" \
     -d "nip_baru=123456789&nama=John Doe&pns_id=PNS001&link=https://example.com"
```

### Generate bulk QR codes:
```bash
curl -X POST "http://localhost:8000/generate-bulk-qr" \
     -H "accept: application/zip" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_excel_file.xlsx" \
     -o qr_codes.zip
```

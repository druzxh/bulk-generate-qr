from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import RoundedModuleDrawer
import io
import os
import zipfile
from typing import List, Optional
import tempfile
import json
from PIL import Image
import uuid
from openpyxl import load_workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment

app = FastAPI(
    title="QR Code Generator API",
    description="API untuk membaca file Excel dan generate QR code dari data NO, ID, NOMOR INDUK PPPK, NAMA, STATUS, LINK",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create directories
os.makedirs("uploads", exist_ok=True)
os.makedirs("qr_codes", exist_ok=True)
os.makedirs("temp", exist_ok=True)

@app.get("/")
async def root():
    """
    Root endpoint dengan informasi API
    """
    return {
        "message": "QR Code Generator API",
        "version": "1.0.0",
        "description": "API untuk membaca file Excel dan generate QR code",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "upload_excel": "/upload-excel",
            "generate_qr": "/generate-qr",
            "generate_bulk_qr": "/generate-bulk-qr"
        }
    }

@app.post("/upload-excel")
async def upload_excel(file: UploadFile = File(...)):
    """
    Upload file Excel dan tampilkan preview data
    
    Expected columns: NO, ID, NOMOR INDUK PPPK, NAMA, STATUS, LINK
    """
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="File harus berformat Excel (.xlsx atau .xls)")
    
    try:
        # Save uploaded file
        file_path = f"uploads/{file.filename}"
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Read Excel file
        df = pd.read_excel(file_path)
        
        # Check required columns
        required_columns = ['NO', 'ID', 'NOMOR INDUK PPPK', 'NAMA', 'STATUS', 'LINK']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise HTTPException(
                status_code=400, 
                detail=f"Kolom yang hilang: {', '.join(missing_columns)}. Kolom yang diperlukan: {', '.join(required_columns)}"
            )
        
        # Convert to dict for response
        data = df[required_columns].to_dict('records')
        
        return {
            "message": "File Excel berhasil diupload",
            "filename": file.filename,
            "total_rows": len(data),
            "columns": required_columns,
            "preview_data": data[:5],  # Show first 5 rows
            "file_path": file_path
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/generate-qr")
async def generate_single_qr(
    nip_baru: str,
    nama: str,
    pns_id: str,
    link: str,
    size: Optional[int] = Query(10, description="Ukuran QR code (1-40)"),
    border: Optional[int] = Query(4, description="Border QR code"),
    format: Optional[str] = Query("PNG", description="Format output (PNG/JPEG)")
):
    """
    Generate QR code untuk satu data
    """
    try:
        # QR code hanya berisi LINK saja
        qr_data = link
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=size,
            border=border,
        )
        
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        # Create image with styled appearance
        img = qr.make_image(
            image_factory=StyledPilImage,
            module_drawer=RoundedModuleDrawer()
        )
        
        # Save to memory
        img_io = io.BytesIO()
        img_format = format.upper()
        img.save(img_io, img_format)
        img_io.seek(0)
        
        # Generate filename
        safe_nama = "".join(c for c in nama if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = f"qr_{safe_nama}_{nip_baru}.{img_format.lower()}"
        
        return StreamingResponse(
            io.BytesIO(img_io.read()),
            media_type=f"image/{img_format.lower()}",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating QR code: {str(e)}")

@app.post("/generate-bulk-qr")
async def generate_bulk_qr_from_excel(
    file: UploadFile = File(...),
    size: Optional[int] = Query(10, description="Ukuran QR code (1-40)"),
    border: Optional[int] = Query(4, description="Border QR code"),
    format: Optional[str] = Query("PNG", description="Format output (PNG/JPEG)"),
    include_excel: Optional[bool] = Query(True, description="Apakah menyertakan file Excel dengan QR embedded")
):
    """
    Generate QR code untuk semua data dalam file Excel dan return sebagai ZIP.
    Jika include_excel=True, akan menyertakan file Excel dengan kolom QR code tambahan.
    """
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="File harus berformat Excel (.xlsx atau .xls)")
    
    try:
        # Save uploaded file
        file_path = f"uploads/{file.filename}"
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Read Excel file
        df = pd.read_excel(file_path)
        
        # Check required columns - support multiple formats
        format1_columns = ['NO', 'ID', 'NOMOR INDUK PPPK', 'NAMA', 'STATUS', 'LINK']
        format2_columns = ['NO', 'ID', 'NOMOR INDUK PPPK', 'NAMA', 'STATUS', 'LINK']
        
        # Check which format is being used
        if all(col in df.columns for col in format1_columns):
            required_columns = format1_columns
            column_mapping = {
                'NO': 'NO', 
                'ID': 'ID', 
                'NOMOR_INDUK': 'NOMOR INDUK PPPK', 
                'NAMA': 'NAMA',
                'STATUS': 'STATUS', 
                'LINK': 'LINK'
            }
        elif all(col in df.columns for col in format2_columns):
            required_columns = format2_columns
            column_mapping = {
                'NO': 'NIP BARU', 
                'ID': 'PNS ID', 
                'NOMOR_INDUK': 'NIP BARU', 
                'NAMA': 'NAMA',
                'STATUS': 'AKTIF',  # Default status
                'LINK': 'LINK'
            }
        else:
            missing_format1 = [col for col in format1_columns if col not in df.columns]
            missing_format2 = [col for col in format2_columns if col not in df.columns]
            raise HTTPException(
                status_code=400, 
                detail=f"Format file tidak sesuai. Format 1 - kolom yang hilang: {', '.join(missing_format1)}. Format 2 - kolom yang hilang: {', '.join(missing_format2)}"
            )
        
        # Create temporary directory for QR codes
        temp_dir = f"temp/{uuid.uuid4()}"
        os.makedirs(temp_dir, exist_ok=True)
        
        # Generate QR codes for each row
        generated_files = []
        qr_images_for_excel = []
        
        for index, row in df.iterrows():
            # QR code hanya berisi LINK saja
            qr_data = str(row['LINK'])
            
            if required_columns == format1_columns:
                safe_nama = "".join(c for c in str(row['NAMA']) if c.isalnum() or c in (' ', '-', '_')).rstrip()
                filename = f"qr_{safe_nama}_{row['NOMOR INDUK PPPK']}.{format.lower()}"
            else:  # format2_columns
                safe_nama = "".join(c for c in str(row['NAMA']) if c.isalnum() or c in (' ', '-', '_')).rstrip()
                filename = f"qr_{safe_nama}_{row['NOMOR INDUK PPPK']}.{format.lower()}"
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=size,
                border=border,
            )
            
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            # Create image
            img = qr.make_image(
                image_factory=StyledPilImage,
                module_drawer=RoundedModuleDrawer()
            )
            
            # Save image for ZIP
            qr_file_path = os.path.join(temp_dir, filename)
            img.save(qr_file_path, format.upper())
            generated_files.append((qr_file_path, filename))
            
            # Save QR image info for Excel embedding
            if include_excel:
                qr_images_for_excel.append({
                    'row_index': index,
                    'image_path': qr_file_path,
                    'image': img
                })
        
        # Create Excel file with embedded QR codes if requested
        excel_with_qr_path = None
        if include_excel:
            excel_with_qr_path = await create_excel_with_qr_codes(
                file_path, df, qr_images_for_excel, temp_dir
            )
        
        # Create ZIP file
        zip_path = f"temp/qr_codes_{uuid.uuid4()}.zip"
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            # Add individual QR code images
            for qr_file_path, filename in generated_files:
                zipf.write(qr_file_path, filename)
            
            # Add Excel file with QR codes if created
            if excel_with_qr_path and os.path.exists(excel_with_qr_path):
                base_filename = os.path.splitext(file.filename)[0]
                excel_filename_in_zip = f"{base_filename}_with_qr_codes.xlsx"
                zipf.write(excel_with_qr_path, excel_filename_in_zip)
        
        # Clean up individual files
        for qr_file_path, _ in generated_files:
            if os.path.exists(qr_file_path):
                os.remove(qr_file_path)
        
        if excel_with_qr_path and os.path.exists(excel_with_qr_path):
            os.remove(excel_with_qr_path)
            
        if os.path.exists(temp_dir):
            os.rmdir(temp_dir)
        
        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename=f"qr_codes_{len(generated_files)}_files.zip",
            headers={"Content-Disposition": f"attachment; filename=qr_codes_{len(generated_files)}_files.zip"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating bulk QR codes: {str(e)}")

async def create_excel_with_qr_codes(original_file_path: str, df: pd.DataFrame, qr_images: list, temp_dir: str) -> str:
    """
    Membuat file Excel baru dengan QR code yang di-embed ke dalam kolom QR CODE yang sudah ada
    """
    try:
        # Load workbook menggunakan openpyxl
        wb = load_workbook(original_file_path)
        ws = wb.active
        
        # Cari kolom QR CODE yang sudah ada
        qr_col = None
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=1, column=col).value
            if cell_value and ('QR' in str(cell_value).upper() and 'CODE' in str(cell_value).upper()):
                qr_col = col
                break
        
        # Jika tidak ada kolom QR CODE, tambahkan di kolom terakhir
        if qr_col is None:
            qr_col = ws.max_column + 1
            ws.cell(row=1, column=qr_col, value="QR CODE")
        
        # Set lebar kolom untuk QR code
        column_letter = ws.cell(row=1, column=qr_col).column_letter
        ws.column_dimensions[column_letter].width = 20
        
        # Set center alignment untuk semua kolom dan semua baris
        center_alignment = Alignment(horizontal='center', vertical='center')
        
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
            for cell in row:
                if cell.value is not None:  # Hanya apply alignment jika ada value
                    cell.alignment = center_alignment
        
        # Embed QR images
        for qr_info in qr_images:
            row_num = qr_info['row_index'] + 2  # +2 karena index 0-based dan row 1 adalah header
            
            # Resize QR image untuk Excel (lebih kecil)
            qr_img_pil = qr_info['image'].resize((80, 80))  # Resize to 80x80 pixels
            
            # Save resized image temporarily
            resized_qr_path = os.path.join(temp_dir, f"qr_resized_{qr_info['row_index']}.png")
            qr_img_pil.save(resized_qr_path, "PNG")
            
            # Add image to Excel
            excel_img = ExcelImage(resized_qr_path)
            
            # Position image in cell QR CODE
            cell_address = f"{column_letter}{row_num}"
            excel_img.anchor = cell_address
            
            # Set row height untuk mengakomodasi image
            ws.row_dimensions[row_num].height = 60
            
            ws.add_image(excel_img)
        
        # Save file Excel baru
        excel_output_path = os.path.join(temp_dir, f"updated_with_qr_images_{uuid.uuid4()}.xlsx")
        wb.save(excel_output_path)
        
        # Clean up resized images
        for qr_info in qr_images:
            resized_path = os.path.join(temp_dir, f"qr_resized_{qr_info['row_index']}.png")
            if os.path.exists(resized_path):
                os.remove(resized_path)
        
        return excel_output_path
        
    except Exception as e:
        raise Exception(f"Error creating Excel with QR codes: {str(e)}")

@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {"status": "healthy", "message": "QR Code Generator API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

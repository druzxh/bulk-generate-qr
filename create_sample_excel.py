import pandas as pd

# Create sample Excel file
data = {
    'NIP BARU': ['123456789', '987654321', '456789123', '789123456', '321654987'],
    'NAMA': ['John Doe', 'Jane Smith', 'Bob Johnson', 'Alice Brown', 'Charlie Wilson'],
    'PNS ID': ['PNS001', 'PNS002', 'PNS003', 'PNS004', 'PNS005'],
    'LINK': [
        'https://example.com/john',
        'https://example.com/jane', 
        'https://example.com/bob',
        'https://example.com/alice',
        'https://example.com/charlie'
    ]
}

df = pd.DataFrame(data)
df.to_excel('sample_data.xlsx', index=False)
print("Sample Excel file 'sample_data.xlsx' created successfully!")

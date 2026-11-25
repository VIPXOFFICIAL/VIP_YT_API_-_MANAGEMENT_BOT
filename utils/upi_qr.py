# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import qrcode
from io import BytesIO
import urllib.parse
import config

def generate_upi_qr_bytes(amount: float, ref_note: str) -> BytesIO:
    """Generate a dynamic UPI QR Code as an in-memory BytesIO object."""
    payee_address = config.UPI_ID
    payee_name = urllib.parse.quote(config.UPI_NAME)
    transaction_note = urllib.parse.quote(ref_note)
    
    upi_url = f"upi://pay?pa={payee_address}&pn={payee_name}&am={amount:.2f}&cu=INR&tn={transaction_note}"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(upi_url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    bio = BytesIO()
    bio.name = f"upi_qr_{ref_note}.png"
    img.save(bio, "PNG")
    bio.seek(0)
    
    return bio
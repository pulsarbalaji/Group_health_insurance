import qrcode
import base64
from io import BytesIO

def generate_qr_code(data: dict) -> str:
    """
    Generates a QR code for given data and returns it as base64 string.
    """
    qr_text = (
        f"Insurance Company: {data.get('insurance_company')}\n"
        f"Policy No: {data.get('policy_number')}\n"
        f"Insured Name: {data.get('insured_name')}\n"
        f"Policy Period: {data.get('start_date')} to {data.get('end_date')}"
    )
    
    qr = qrcode.QRCode(
        version=1,  # size
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_text)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    # Convert to base64
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    img_str = base64.b64encode(buffer.getvalue()).decode("utf-8")

    return f"data:image/png;base64,{img_str}"

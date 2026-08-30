import smtplib
from email.message import EmailMessage
from app.config import settings

def send_welcome_email(to_email: str, first_name: str, temp_password: str, tenant_name: str):
    if not settings.SMTP_HOST or not settings.SMTP_USER:
        print(f"SMTP not configured. Skipping welcome email to {to_email}.")
        print(f"[DEBUG] Password generated: {temp_password}")
        return

    msg = EmailMessage()
    msg['Subject'] = f"Welcome to Ralixar EXIM GTM - {tenant_name}"
    msg['From'] = settings.SMTP_FROM_EMAIL
    msg['To'] = to_email

    html_content = f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; max-width: 600px; margin: 0 auto;">
            <div style="text-align: center; margin-bottom: 20px;">
                <img src="https://via.placeholder.com/150x50.png?text=Ralixar+Logo" alt="Ralixar Logo" />
            </div>
            <h2 style="color: #0b2e59;">Welcome to Ralixar!</h2>
            <p>Hi {first_name},</p>
            <p>Your Tenant Administrator account has been successfully provisioned for <strong>{tenant_name}</strong>.</p>
            <p>You can now log into the Ralixar EXIM GTM Console using the following temporary credentials:</p>
            
            <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #0b2e59; margin: 20px 0; border-radius: 4px;">
                <p style="margin: 5px 0;"><strong>Email:</strong> {to_email}</p>
                <p style="margin: 5px 0;"><strong>Temporary Password:</strong> <span style="font-family: monospace; background: #e9ecef; padding: 2px 6px; border-radius: 3px;">{temp_password}</span></p>
            </div>
            
            <p style="color: #d9534f; font-weight: bold;">Please change this password immediately upon logging in to secure your account.</p>
            
            <p style="margin-top: 30px;">Best regards,<br><strong>The Ralixar Platform Team</strong></p>
        </body>
    </html>
    """
    
    msg.set_content(f"Welcome to Ralixar! Your password is {temp_password}")
    msg.add_alternative(html_content, subtype='html')

    try:
        # Use TLS
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
            print(f"Welcome email successfully sent to {to_email}")
    except Exception as e:
        print(f"Failed to send email to {to_email}: {str(e)}")

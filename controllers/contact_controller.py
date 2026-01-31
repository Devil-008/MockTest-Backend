from flask import request, jsonify
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

def send_contact_email():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    subject = data.get('subject')
    message = data.get('message')

    if not all([name, email, subject, message]):
        return jsonify({"message": "All fields are required"}), 400

    # Email configuration
    sender_email = "himanshumahata355@gmail.com"
    app_password = "bhly dyop unvw ypns"
    receiver_email = "himanshumahata355@gmail.com"

    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = receiver_email
        msg['Subject'] = f"MockTest Contact: {subject}"

        # HTML Email body
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #0f172a;">
            <table width="100%" cellpadding="0" cellspacing="0" style="background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%); padding: 40px 20px;">
                <tr>
                    <td align="center">
                        <table width="600" cellpadding="0" cellspacing="0" style="background: rgba(255,255,255,0.1); border-radius: 20px; border: 1px solid rgba(255,255,255,0.1); overflow: hidden;">
                            <!-- Header -->
                            <tr>
                                <td style="background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); padding: 30px; text-align: center;">
                                    <h1 style="margin: 0; color: white; font-size: 28px; font-weight: bold;">📩 New Contact Message</h1>
                                    <p style="margin: 10px 0 0 0; color: rgba(255,255,255,0.8); font-size: 14px;">MockTest Contact Form Submission</p>
                                </td>
                            </tr>
                            
                            <!-- Contact Details -->
                            <tr>
                                <td style="padding: 30px;">
                                    <table width="100%" cellpadding="0" cellspacing="0" style="background: rgba(255,255,255,0.05); border-radius: 12px; border: 1px solid rgba(255,255,255,0.1);">
                                        <tr>
                                            <td style="padding: 20px;">
                                                <table width="100%" cellpadding="0" cellspacing="0">
                                                    <tr>
                                                        <td style="padding: 12px 0; border-bottom: 1px solid rgba(255,255,255,0.1);">
                                                            <span style="color: #60a5fa; font-size: 12px; text-transform: uppercase; letter-spacing: 1px;">👤 From</span>
                                                            <p style="margin: 5px 0 0 0; color: white; font-size: 18px; font-weight: 600;">{name}</p>
                                                        </td>
                                                    </tr>
                                                    <tr>
                                                        <td style="padding: 12px 0; border-bottom: 1px solid rgba(255,255,255,0.1);">
                                                            <span style="color: #60a5fa; font-size: 12px; text-transform: uppercase; letter-spacing: 1px;">📧 Email</span>
                                                            <p style="margin: 5px 0 0 0;"><a href="mailto:{email}" style="color: #a78bfa; font-size: 16px; text-decoration: none;">{email}</a></p>
                                                        </td>
                                                    </tr>
                                                    <tr>
                                                        <td style="padding: 12px 0;">
                                                            <span style="color: #60a5fa; font-size: 12px; text-transform: uppercase; letter-spacing: 1px;">📝 Subject</span>
                                                            <p style="margin: 5px 0 0 0; color: white; font-size: 16px;">{subject}</p>
                                                        </td>
                                                    </tr>
                                                </table>
                                            </td>
                                        </tr>
                                    </table>
                                </td>
                            </tr>
                            
                            <!-- Message -->
                            <tr>
                                <td style="padding: 0 30px 30px 30px;">
                                    <div style="background: linear-gradient(135deg, rgba(59,130,246,0.1) 0%, rgba(139,92,246,0.1) 100%); border-radius: 12px; border: 1px solid rgba(139,92,246,0.3); padding: 25px;">
                                        <span style="color: #a78bfa; font-size: 12px; text-transform: uppercase; letter-spacing: 1px;">💬 Message</span>
                                        <p style="margin: 15px 0 0 0; color: rgba(255,255,255,0.9); font-size: 15px; line-height: 1.8; white-space: pre-wrap;">{message}</p>
                                    </div>
                                </td>
                            </tr>
                            
                            <!-- Reply Button -->
                            <tr>
                                <td style="padding: 0 30px 30px 30px; text-align: center;">
                                    <a href="mailto:{email}?subject=Re: {subject}" style="display: inline-block; background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); color: white; text-decoration: none; padding: 15px 40px; border-radius: 12px; font-weight: bold; font-size: 16px;">↩️ Reply to {name}</a>
                                </td>
                            </tr>
                            
                            <!-- Footer -->
                            <tr>
                                <td style="background: rgba(0,0,0,0.2); padding: 20px; text-align: center; border-top: 1px solid rgba(255,255,255,0.1);">
                                    <p style="margin: 0; color: rgba(255,255,255,0.4); font-size: 12px;">This email was sent from the MockTest contact form</p>
                                    <p style="margin: 5px 0 0 0; color: rgba(255,255,255,0.3); font-size: 11px;">© 2026 MockTest Platform</p>
                                </td>
                            </tr>
                        </table>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html_body, 'html'))

        # Connect to Gmail SMTP server
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        
        # Send email
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()

        return jsonify({"message": "Email sent successfully"}), 200

    except Exception as e:
        return jsonify({"message": f"Failed to send email: {str(e)}"}), 500

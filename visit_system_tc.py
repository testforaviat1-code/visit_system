import imaplib
import email
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import re
import qrcode
import time
from datetime import datetime

# ==========================
#  AYARLAR
# ==========================
IMAP_SERVER = "imap.gmail.com"
SMTP_SERVER = "smtp.gmail.com"
EMAIL_USER = "testforaviat1@gmail.com"
EMAIL_PASS = "ljus arjo frzv zrlx"

IMAP_CHECK_INTERVAL = 15  # saniye, test için kısa

LOG_FILE = "mail_log.txt"

# ==========================
#  YARDIMCI FONKSİYONLAR
# ==========================
def log_yaz(mesaj):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {mesaj}\n")
    print(mesaj)

def mail_gonder(alici, konu, mesaj, qr_yolu=None):
    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL_USER
        msg["To"] = alici
        msg["Subject"] = konu
        msg.attach(MIMEText(mesaj, "plain"))

        if qr_yolu:
            with open(qr_yolu, "rb") as f:
                img = MIMEImage(f.read())
                img.add_header("Content-ID", "<qr>")
                msg.attach(img)

        with smtplib.SMTP_SSL(SMTP_SERVER, 465) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)
        log_yaz(f"✅ Mail gönderildi -> {alici}, konu: {konu}")
    except Exception as e:
        log_yaz(f"❌ Mail gönderilemedi -> {alici}: {e}")

def qr_olustur(token):
    token_clean = re.sub(r"[^\w\-]", "_", token)
    dosya_adi = f"QR_{token_clean}.png"
    img = qrcode.make(token)
    img.save(dosya_adi)
    return dosya_adi

def mail_isle(msg):
    try:
        mail_from = msg["From"]
        mail_body = ""

        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    mail_body += part.get_payload(decode=True).decode(errors="ignore")
        else:
            mail_body = msg.get_payload(decode=True).decode(errors="ignore")

        mail_body = mail_body.replace("\r", " ").replace("\n", " ")

        # Ad / İsim, Soyad / Soyisim, TC kontrol
        ad_eslesme = re.search(r"(?i)\b(ad|isim)\b\s*[:\-]?\s*([A-Za-zÇÖÜĞİŞçöüğış]+)", mail_body)
        soyad_eslesme = re.search(r"(?i)\b(soyad|soy isim|soyisim)\b\s*[:\-]?\s*([A-Za-zÇÖÜĞİŞçöüğış]+)", mail_body)
        tc_eslesme = re.search(r"(?i)\b(tc)\b\s*[:\-]?\s*(\d{11})", mail_body)  # TC 11 haneli olacak

        if not ad_eslesme or not soyad_eslesme or not tc_eslesme:
            mail_gonder(
                mail_from,
                "❌ Başvuru Reddedildi",
                "Başvurunuz reddedildi. Lütfen ad, soyad ve TC bilgilerinizi eksiksiz girin (TC 11 haneli)."
            )
            log_yaz(f"❌ Red -> {mail_from} (Ad, Soyad veya TC eksik)")
            return

        isim = ad_eslesme.group(2).strip()
        soyisim = soyad_eslesme.group(2).strip()
        tc = tc_eslesme.group(2).strip()
        token = f"{isim}_{soyisim}_{tc}_{datetime.now().strftime('%H%M%S')}"

        qr_yolu = qr_olustur(token)
        mail_gonder(
            mail_from,
            "✅ Ziyaret Onayı",
            f"Merhaba {isim} {soyisim}, ziyaretiniz onaylandı.\nTC: {tc}\nQR kodunuz ektedir.",
            qr_yolu
        )
        log_yaz(f"✅ Onay -> {mail_from}, {isim} {soyisim} ({tc})")

    except Exception as e:
        log_yaz(f"❌ Hata mail işlenirken -> {e}")

# ==========================
#  ANA DÖNGÜ
# ==========================
def sistem_baslat():
    log_yaz("🚀 Sistem başlatıldı. IMAP'e bağlanılıyor...")

    while True:
        try:
            mail = imaplib.IMAP4_SSL(IMAP_SERVER, 993)
            mail.login(EMAIL_USER, EMAIL_PASS)
            mail.select("inbox")

            _, veri = mail.search(None, "UNSEEN")
            mailler = veri[0].split()

            for numara in mailler:
                _, veri = mail.fetch(numara, "(RFC822)")
                raw = veri[0][1]
                msg = email.message_from_bytes(raw)
                mail_isle(msg)

            mail.logout()
            time.sleep(IMAP_CHECK_INTERVAL)

        except Exception as e:
            log_yaz(f"❌ IMAP hatası: {e}")
            time.sleep(15)

# ==========================
#  ÇALIŞTIR
# ==========================
if __name__ == "__main__":
    sistem_baslat()

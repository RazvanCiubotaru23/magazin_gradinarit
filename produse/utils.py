from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from decimal import Decimal, ROUND_HALF_UP

# inregistrare fonturi
pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial Bold', 'C:/Windows/Fonts/arialbd.ttf'))

def genereaza_factura_pdf(comanda):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 50

    #  Logo ai titlu factura
    p.setFont("Arial Bold", 18)
    factura_text = "FACTURA"
    text_width = pdfmetrics.stringWidth(factura_text, "Arial Bold", 18)
    p.drawString((width - text_width) / 2, y, factura_text)

    p.setFont("Arial", 11)
    p.drawString(400, y - 35, f"Factura nr: {comanda.id:05d}")
    p.drawString(400, y - 50, "Cota TVA: 19%")
    y -= 70

    #Detalii Furnizor / Client
    p.setFont("Arial Bold", 12)
    p.drawString(50, y, "Furnizor:")
    p.drawString(300, y, "Client:")
    y -= 15
    p.setFont("Arial", 10)
    p.drawString(50, y, "Grădina Verde SRL")
    p.drawString(300, y, comanda.detaillivrare.nume)
    y -= 13
    p.drawString(50, y, "CUI: RO12345678")
    p.drawString(300, y, f"Telefon: {comanda.detaillivrare.telefon}")
    y -= 13
    p.drawString(50, y, "Str. Florilor, nr. 10, Brașov")
    p.drawString(300, y, f"Adresa: {comanda.detaillivrare.adresa}")
    y -= 13
    p.drawString(50, y, "Email: contact@gradinaverde.ro")
    p.drawString(300, y, f"Plată: {comanda.detaillivrare.metoda_plata.capitalize()}")
    y -= 30

    #Tabel produse
    p.setFont("Arial Bold", 11)
    p.drawString(50, y, "Nr.")
    p.drawString(80, y, "Denumirea produsului/serviciului")
    p.drawString(330, y, "Cant.")
    p.drawString(370, y, "Preț unitar")
    p.drawString(450, y, "Valoare")
    y -= 15
    p.line(50, y, width - 50, y)
    y -= 10

    p.setFont("Arial", 10)
    total_general = Decimal("0.00")

    for idx, item in enumerate(comanda.comandaprodus_set.all(), start=1):
        produs = item.produs
        pret_unitar = getattr(produs, 'pret_discount', produs.pret)
        total_linie = pret_unitar * item.cantitate
        p.drawString(50, y, str(idx))
        p.drawString(80, y, produs.nume)
        p.drawString(330, y, str(item.cantitate))
        p.drawRightString(430, y, f"{pret_unitar:.2f} RON")
        p.drawRightString(530, y, f"{total_linie:.2f} RON")
        y -= 18
        total_general += total_linie

    #Calcul TVA si totaluri
    y -= 10
    p.line(50, y, width - 50, y)
    y -= 20

    tva = (total_general * Decimal("19") / Decimal("119")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_fara_tva = (total_general - tva).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    p.setFont("Arial Bold", 11)
    p.drawRightString(530, y, f"Total fără TVA: {total_fara_tva:.2f} RON")
    y -= 15
    p.drawRightString(530, y, f"TVA 19%: {tva:.2f} RON")
    y -= 15
    p.setFont("Arial Bold", 12)
    p.setFillColor(colors.green)
    p.drawRightString(530, y, f"TOTAL DE PLATĂ: {total_general:.2f} RON")
    p.setFillColor(colors.black)

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer

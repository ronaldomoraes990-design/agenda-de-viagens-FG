import io, re, os
from pathlib import Path
from datetime import datetime
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

try:
    import fitz
except Exception:
    fitz = None

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
except Exception:
    canvas = None

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH = BASE_DIR / "assets" / "template_exato.png"

NAVY = (3, 31, 74)
ORANGE = (255, 101, 0)
WHITE = (255, 255, 255)
LIGHT = (248, 250, 253)

st.set_page_config(page_title="FG Agenda Executiva Online", page_icon="✈️", layout="wide")

CSS = """
<style>
.main { background: #f5f7fb; }
.block-container { padding-top: 1.5rem; }
.fg-card { background: white; border: 1px solid #e6ebf2; border-radius: 16px; padding: 18px; box-shadow: 0 8px 24px rgba(3,31,74,.08); }
.fg-title { color:#031f4a; font-weight:800; font-size: 32px; margin-bottom: 0; }
.fg-sub { color:#4b5563; font-size: 15px; margin-top: 0; }
.stButton>button { background:#ff6500; color:white; border:none; border-radius:10px; font-weight:700; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def font_path(bold=False):
    candidates = [
        "C:/Windows/Fonts/verdanab.ttf" if bold else "C:/Windows/Fonts/verdana.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return None


def get_font(size, bold=False):
    p = font_path(bold)
    return ImageFont.truetype(p, size) if p else ImageFont.load_default()


def fit_font(draw, text, max_w, size, min_size=8, bold=False):
    text = str(text or "")
    while size >= min_size:
        f = get_font(size, bold)
        if draw.textbbox((0, 0), text, font=f)[2] <= max_w:
            return f
        size -= 1
    return get_font(min_size, bold)


def cover(draw, box, fill=WHITE, radius=6):
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def write_fit(draw, xy, text, max_w, size=18, color=NAVY, bold=False, anchor=None):
    f = fit_font(draw, str(text or ""), max_w, size, bold=bold)
    draw.text(xy, str(text or ""), font=f, fill=color, anchor=anchor)


def br_money(v):
    if v in [None, ""]:
        return ""
    s = str(v).strip()
    if s.startswith("R$"):
        return s
    try:
        num = float(s.replace(".", "").replace(",", "."))
        return "R$ " + f"{num:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return s


def money_to_float(v):
    if not v:
        return 0.0
    s = str(v).replace("R$", "").replace(".", "").replace(",", ".").strip()
    try:
        return float(s)
    except Exception:
        return 0.0


def default_data():
    return {
        "passageiro": "PAULO ROBERTO OLIVEIRA DA SILVA",
        "email": "email@fgviagens.com.br",
        "telefone": "55 11 98201.8401",
        "data_ida": "24/06/2026", "dia_ida": "QUARTA-FEIRA", "voo_ida": "LA3284", "loc_ida": "F1JPNJ",
        "origem_ida": "GRU", "cidade_origem_ida": "São Paulo", "aero_origem_ida": "Guarulhos",
        "destino_ida": "CWB", "cidade_destino_ida": "Curitiba", "aero_destino_ida": "Afonso Pena",
        "partida_ida": "08h00", "chegada_ida": "09h00", "classe_ida": "Econômica", "familia_ida": "LIGHT", "aeronave_ida": "AIRBUS 321", "base_ida": "GFEXOM1",
        "data_volta": "25/06/2026", "dia_volta": "QUINTA-FEIRA", "voo_volta": "AD4831", "loc_volta": "WGNH7YY",
        "origem_volta": "CWB", "cidade_origem_volta": "Curitiba", "aero_origem_volta": "Afonso Pena",
        "destino_volta": "GRU", "cidade_destino_volta": "São Paulo", "aero_destino_volta": "Guarulhos",
        "partida_volta": "18h45", "chegada_volta": "19h55", "classe_volta": "Econômica", "familia_volta": "LIGHT", "aeronave_volta": "EMBRAER E195", "base_volta": "N14G3XBG",
        "bilhete_ida": "957 2291006011", "bilhete_volta": "577 0008893384", "valor_ida": "633,90", "valor_volta": "523,86",
        "hotel_nome": "Hotel Intercity Curitiba", "hotel_endereco": "Rua Comendador Araújo, 730 – Batel\nCuritiba – PR", "checkin": "24/06/2026", "checkout": "25/06/2026", "regime": "Café da manhã",
        "consultor": "RONALDO MORAES", "consultor_tel": "11 97811-9011", "consultor_email": "ronaldo@fgviagens.com.br",
    }


def uploaded_pdf_to_text(uploaded_file):
    if uploaded_file is None or fitz is None:
        return ""
    data = uploaded_file.read()
    uploaded_file.seek(0)
    txt = ""
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        for page in doc:
            txt += page.get_text("text") + "\n"
    except Exception:
        return ""
    return txt


def extract_ticket(text, data):
    t = re.sub(r"\s+", " ", text or " ")
    m = re.search(r"(?:PASSAGEIRO|PASSENGER|NOME|PAX)[:\s]+([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]{8,})", t, re.I)
    if m: data["passageiro"] = m.group(1).strip()[:42]
    locs = re.findall(r"\b[A-Z0-9]{6}\b", t)
    if locs:
        data["loc_ida"] = locs[0]
        data["loc_volta"] = locs[1] if len(locs) > 1 else locs[0]
    bil = re.findall(r"\b(?:957|577|127|071|230|176|001|016)\s?\d{10}\b", t)
    if bil:
        data["bilhete_ida"] = bil[0]
        if len(bil) > 1: data["bilhete_volta"] = bil[1]
    voos = re.findall(r"\b(?:LA|AD|G3|JJ|TP|LH|AA|EK|AF|KL|IB|CM)\s?\d{3,5}\b", t, re.I)
    if voos:
        data["voo_ida"] = voos[0].replace(" ", "").upper()
        if len(voos) > 1: data["voo_volta"] = voos[1].replace(" ", "").upper()
    dates = re.findall(r"\b\d{2}/\d{2}/\d{4}\b", t)
    if dates:
        data["data_ida"] = dates[0]
        if len(dates) > 1: data["data_volta"] = dates[1]
    times = re.findall(r"\b\d{1,2}[:h]\d{2}\b", t)
    if len(times) >= 2:
        data["partida_ida"] = times[0].replace(":", "h")
        data["chegada_ida"] = times[1].replace(":", "h")
    if len(times) >= 4:
        data["partida_volta"] = times[2].replace(":", "h")
        data["chegada_volta"] = times[3].replace(":", "h")
    aps = [a for a in re.findall(r"\b[A-Z]{3}\b", t) if a not in {"CPF","CNPJ","ADT","PDF","POR","COM","DIA","CIA","TAR"}]
    if len(aps) >= 2:
        data["origem_ida"], data["destino_ida"] = aps[0], aps[1]
    if len(aps) >= 4:
        data["origem_volta"], data["destino_volta"] = aps[2], aps[3]
    vals = [v.replace("R$", "").strip() for v in re.findall(r"R\$\s?\d{1,3}(?:\.\d{3})*,\d{2}|\b\d{1,3}(?:\.\d{3})*,\d{2}\b", t)]
    if vals:
        data["valor_ida"] = vals[0]
        if len(vals) > 1: data["valor_volta"] = vals[1]
    return data


def extract_hotel(text, data):
    t = text or ""
    compact = re.sub(r"\s+", " ", t)
    m = re.search(r"(?:HOTEL|HOSPEDAGEM|ACOMODAÇÃO)[:\s-]+(.{5,60})", compact, re.I)
    if m: data["hotel_nome"] = m.group(1).strip()[:45]
    dates = re.findall(r"\b\d{2}/\d{2}/\d{4}\b", compact)
    if len(dates) >= 2:
        data["checkin"], data["checkout"] = dates[0], dates[1]
    if re.search(r"café|breakfast", compact, re.I):
        data["regime"] = "Café da manhã"
    return data


def generate_image(data):
    im = Image.open(TEMPLATE_PATH).convert("RGB")
    d = ImageDraw.Draw(im)
    # Passageiro e contato
    cover(d, (126, 300, 525, 350)); write_fit(d, (132, 312), data["passageiro"], 385, 22, NAVY, True)
    cover(d, (560, 304, 790, 330)); write_fit(d, (600, 306), data.get("email", ""), 190, 16, NAVY)
    cover(d, (825, 304, 980, 330)); write_fit(d, (825, 306), data.get("telefone", ""), 150, 16, NAVY)
    # IDA
    cover(d, (165, 404, 515, 430)); write_fit(d, (165, 404), data["data_ida"], 110, 18, NAVY, True); write_fit(d, (285,404), "|", 10, 18); write_fit(d, (315,404), data["dia_ida"], 180, 14, NAVY)
    cover(d, (385, 455, 516, 548)); write_fit(d, (428, 464), data["voo_ida"], 88, 19, NAVY, True); write_fit(d, (420,507), "LOCALIZADOR", 90, 11, NAVY); write_fit(d, (435,527), data["loc_ida"], 75, 17, ORANGE, True)
    cover(d, (145, 552, 240, 628)); write_fit(d, (150, 557), data["origem_ida"], 82, 28, NAVY, True); write_fit(d, (150,590), data["cidade_origem_ida"], 88, 12, NAVY); write_fit(d, (150,610), data["aero_origem_ida"], 88, 12, NAVY)
    cover(d, (430, 552, 520, 628)); write_fit(d, (440, 557), data["destino_ida"], 82, 28, NAVY, True); write_fit(d, (440,590), data["cidade_destino_ida"], 88, 12, NAVY); write_fit(d, (440,610), data["aero_destino_ida"], 88, 12, NAVY)
    cover(d, (180, 635, 275, 685)); write_fit(d, (192,642), data["partida_ida"], 78, 22, ORANGE, True); write_fit(d, (196,667), "PARTIDA", 60, 11, NAVY, True)
    cover(d, (435, 635, 520, 685)); write_fit(d, (445,642), data["chegada_ida"], 75, 22, ORANGE, True); write_fit(d, (450,667), "CHEGADA", 65, 11, NAVY, True)
    cover(d, (145, 710, 517, 750));
    labels=[("CLASSE",data["classe_ida"]),("FAMÍLIA TARIFÁRIA",data["familia_ida"]),("AERONAVE",data["aeronave_ida"]),("BASE TARIFÁRIA",data["base_ida"])]
    for x,(lab,val) in zip([145,228,325,426], labels):
        write_fit(d,(x,710),lab,85,9,NAVY); write_fit(d,(x,727),val,85,12,NAVY,True)
    # Hotel
    cover(d, (300, 835, 512, 960)); write_fit(d,(305,835),data["hotel_nome"],200,13,NAVY); write_fit(d,(305,880),data["hotel_endereco"],200,12,NAVY); write_fit(d,(305,928),data["checkin"],80,10,NAVY); write_fit(d,(430,928),data["checkout"],80,10,NAVY); write_fit(d,(305,962),data["regime"],190,12,NAVY)
    # VOLTA
    cover(d, (190, 1015, 520, 1040)); write_fit(d,(200,1015),data["data_volta"],105,18,NAVY,True); write_fit(d,(317,1015),"|",10,18); write_fit(d,(345,1015),data["dia_volta"],160,14,NAVY)
    cover(d, (385, 1063, 516, 1148)); write_fit(d,(428,1071),data["voo_volta"],88,19,NAVY,True); write_fit(d,(420,1110),"LOCALIZADOR",90,11,NAVY); write_fit(d,(435,1130),data["loc_volta"],75,17,ORANGE,True)
    cover(d, (145, 1150, 240, 1228)); write_fit(d,(150,1157),data["origem_volta"],82,27,NAVY,True); write_fit(d,(150,1190),data["cidade_origem_volta"],88,12,NAVY); write_fit(d,(150,1210),data["aero_origem_volta"],88,12,NAVY)
    cover(d, (430, 1150, 520, 1228)); write_fit(d,(440,1157),data["destino_volta"],82,27,NAVY,True); write_fit(d,(440,1190),data["cidade_destino_volta"],88,12,NAVY); write_fit(d,(440,1210),data["aero_destino_volta"],88,12,NAVY)
    cover(d, (180, 1220, 275, 1270)); write_fit(d,(192,1228),data["partida_volta"],78,22,ORANGE,True); write_fit(d,(196,1253),"PARTIDA",60,11,NAVY,True)
    cover(d, (435, 1220, 520, 1270)); write_fit(d,(445,1228),data["chegada_volta"],75,22,ORANGE,True); write_fit(d,(450,1253),"CHEGADA",65,11,NAVY,True)
    cover(d, (145, 1285, 517, 1320));
    labels=[("CLASSE",data["classe_volta"]),("FAMÍLIA TARIFÁRIA",data["familia_volta"]),("AERONAVE",data["aeronave_volta"]),("BASE TARIFÁRIA",data["base_volta"])]
    for x,(lab,val) in zip([145,228,325,426], labels):
        write_fit(d,(x,1285),lab,85,9,NAVY); write_fit(d,(x,1302),val,85,12,NAVY,True)
    cover(d, (125, 1322, 515, 1365)); write_fit(d,(127,1324),f"CHEGADA A {data['cidade_destino_volta'].upper()} ({data['destino_volta']})",380,16,NAVY,True); write_fit(d,(127,1350),"Fim da sua viagem. Até a próxima!",260,12,NAVY)
    # Resumo
    cover(d, (565, 492, 974, 692))
    write_fit(d,(590,510),"IDA",80,17,NAVY,True); write_fit(d,(570,542),f"{data['origem_ida']} → {data['destino_ida']}",85,13,NAVY)
    write_fit(d,(690,530),data["loc_ida"],85,16,ORANGE,True,anchor="mm"); write_fit(d,(825,522),data["bilhete_ida"],90,12,NAVY,False,anchor="mm"); write_fit(d,(935,528),br_money(data["valor_ida"]),75,13,NAVY,False,anchor="mm")
    write_fit(d,(590,618),"VOLTA",80,17,NAVY,True); write_fit(d,(570,650),f"{data['origem_volta']} → {data['destino_volta']}",85,13,NAVY)
    write_fit(d,(690,638),data["loc_volta"],85,16,ORANGE,True,anchor="mm"); write_fit(d,(825,630),data["bilhete_volta"],90,12,NAVY,False,anchor="mm"); write_fit(d,(935,638),br_money(data["valor_volta"]),75,13,NAVY,False,anchor="mm")
    total = money_to_float(data["valor_ida"]) + money_to_float(data["valor_volta"])
    cover(d,(807,704,970,745),fill=ORANGE); write_fit(d,(815,710),br_money(total),150,28,WHITE,True)
    # Consultor
    cover(d,(615,1183,930,1350)); write_fit(d,(615,1185),data["consultor"],270,18,NAVY,True); write_fit(d,(615,1213),"Consultor de Viagens Corporativas",270,12,NAVY); write_fit(d,(615,1255),data["consultor_tel"],250,16,NAVY,True); write_fit(d,(615,1298),data["consultor_email"],260,15,NAVY,True); write_fit(d,(615,1345),"Atendimento disponível\n24 horas durante a sua viagem.",260,13,NAVY)
    return im


def image_to_pdf_bytes(img):
    if canvas is None:
        return None
    buf = io.BytesIO()
    page_w, page_h = A4
    c = canvas.Canvas(buf, pagesize=A4)
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")
    img_buf.seek(0)
    iw, ih = img.size
    ratio = min(page_w/iw, page_h/ih)
    w, h = iw*ratio, ih*ratio
    c.drawImage(ImageReader(img_buf), (page_w-w)/2, (page_h-h)/2, width=w, height=h)
    c.save()
    buf.seek(0)
    return buf.getvalue()


if "data" not in st.session_state:
    st.session_state.data = default_data()

st.markdown('<p class="fg-title">FG Agenda Executiva Online</p><p class="fg-sub">Upload do bilhete e voucher de hotel em PDF, revisão dos dados e geração da agenda no modelo FG.</p>', unsafe_allow_html=True)

left, right = st.columns([0.95, 1.05], gap="large")
with left:
    st.markdown('<div class="fg-card">', unsafe_allow_html=True)
    st.subheader("1. Enviar PDFs")
    bilhete = st.file_uploader("Bilhete aéreo em PDF", type=["pdf"], key="bilhete")
    hotel = st.file_uploader("Voucher de hotel em PDF", type=["pdf"], key="hotel")
    if st.button("Ler PDFs e preencher campos"):
        data = st.session_state.data.copy()
        if bilhete:
            data = extract_ticket(uploaded_pdf_to_text(bilhete), data)
        if hotel:
            data = extract_hotel(uploaded_pdf_to_text(hotel), data)
        st.session_state.data = data
        st.success("Leitura concluída. Confira os campos antes de gerar.")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("### 2. Conferir e ajustar")
    data = st.session_state.data.copy()
    tabs = st.tabs(["Passageiro", "Ida", "Hotel", "Volta", "Valores", "Consultor"])
    with tabs[0]:
        data["passageiro"] = st.text_input("Passageiro", data["passageiro"])
        c1,c2 = st.columns(2)
        data["email"] = c1.text_input("E-mail do passageiro", data["email"])
        data["telefone"] = c2.text_input("Telefone", data["telefone"])
    with tabs[1]:
        c1,c2,c3 = st.columns(3)
        data["data_ida"] = c1.text_input("Data ida", data["data_ida"])
        data["dia_ida"] = c2.text_input("Dia ida", data["dia_ida"])
        data["voo_ida"] = c3.text_input("Voo ida", data["voo_ida"])
        c1,c2,c3 = st.columns(3)
        data["origem_ida"] = c1.text_input("Origem", data["origem_ida"])
        data["destino_ida"] = c2.text_input("Destino", data["destino_ida"])
        data["loc_ida"] = c3.text_input("Localizador ida", data["loc_ida"])
        c1,c2 = st.columns(2)
        data["partida_ida"] = c1.text_input("Partida", data["partida_ida"])
        data["chegada_ida"] = c2.text_input("Chegada", data["chegada_ida"])
    with tabs[2]:
        data["hotel_nome"] = st.text_input("Nome do hotel", data["hotel_nome"])
        data["hotel_endereco"] = st.text_area("Endereço", data["hotel_endereco"], height=80)
        c1,c2,c3 = st.columns(3)
        data["checkin"] = c1.text_input("Check-in", data["checkin"])
        data["checkout"] = c2.text_input("Check-out", data["checkout"])
        data["regime"] = c3.text_input("Regime/refeição", data["regime"])
    with tabs[3]:
        c1,c2,c3 = st.columns(3)
        data["data_volta"] = c1.text_input("Data volta", data["data_volta"])
        data["dia_volta"] = c2.text_input("Dia volta", data["dia_volta"])
        data["voo_volta"] = c3.text_input("Voo volta", data["voo_volta"])
        c1,c2,c3 = st.columns(3)
        data["origem_volta"] = c1.text_input("Origem volta", data["origem_volta"])
        data["destino_volta"] = c2.text_input("Destino volta", data["destino_volta"])
        data["loc_volta"] = c3.text_input("Localizador volta", data["loc_volta"])
        c1,c2 = st.columns(2)
        data["partida_volta"] = c1.text_input("Partida volta", data["partida_volta"])
        data["chegada_volta"] = c2.text_input("Chegada volta", data["chegada_volta"])
    with tabs[4]:
        c1,c2 = st.columns(2)
        data["bilhete_ida"] = c1.text_input("Bilhete ida", data["bilhete_ida"])
        data["valor_ida"] = c2.text_input("Valor ida", data["valor_ida"])
        c1,c2 = st.columns(2)
        data["bilhete_volta"] = c1.text_input("Bilhete volta", data["bilhete_volta"])
        data["valor_volta"] = c2.text_input("Valor volta", data["valor_volta"])
    with tabs[5]:
        data["consultor"] = st.text_input("Consultor", data["consultor"])
        data["consultor_tel"] = st.text_input("WhatsApp consultor", data["consultor_tel"])
        data["consultor_email"] = st.text_input("E-mail consultor", data["consultor_email"])
    st.session_state.data = data

with right:
    st.subheader("Prévia da agenda")
    img = generate_image(st.session_state.data)
    st.image(img, use_container_width=True)
    png_buf = io.BytesIO(); img.save(png_buf, format="PNG"); png_bytes = png_buf.getvalue()
    pdf_bytes = image_to_pdf_bytes(img)
    c1, c2 = st.columns(2)
    c1.download_button("Baixar PNG", data=png_bytes, file_name="agenda_fg_viagens.png", mime="image/png")
    if pdf_bytes:
        c2.download_button("Baixar PDF", data=pdf_bytes, file_name="agenda_fg_viagens.pdf", mime="application/pdf")

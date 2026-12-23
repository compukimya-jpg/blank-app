import streamlit as st

from game import Game, RuleError
from game.data import COUNTRIES, DOCTRINES, REACTORS, RESOURCES
from game.simulation import random_action, simulate

st.set_page_config(page_title="Bağ Laboratuvarı", layout="wide")

if "game" not in st.session_state:
    st.session_state.game = Game(["A", "B"], ["TH", "GS"], seed=7)
if "message" not in st.session_state:
    st.session_state.message = ""

language = st.sidebar.selectbox("Language / Dil", ["AR", "TR"])


def label(ar, tr):
    return ar if language == "AR" else tr


def note(text):
    if language == "AR":
        st.markdown(f'<div dir="rtl">{text}</div>', unsafe_allow_html=True)
    else:
        st.write(text)


def run_action(action):
    try:
        action()
        st.session_state.message = label("تم تنفيذ الفعل.", "Eylem uygulandı.")
    except RuleError as error:
        st.session_state.message = str(error)


st.title(label("صراع الروابط — نموذج MVP", "Bağ Laboratuvarı — MVP modeli"))
note(label("نسخة قواعد مصححة ومحرك قابل للاختبار.", "Düzeltilmiş kurallar ve test edilebilir motor."))

with st.sidebar:
    st.header(label("إعداد لعبة جديدة", "Yeni oyun"))
    player_count = st.slider(label("عدد اللاعبين", "Oyuncu sayısı"), 2, 4, 2)
    level = st.selectbox(label("المستوى", "Düzey"), [1, 2, 3], index=1)
    seed = st.number_input(label("بذرة المحاكاة", "Simülasyon tohumu"), value=7)
    if st.button(label("لعبة جديدة", "Yeni oyun")):
        names = [f"P{index + 1}" for index in range(player_count)]
        doctrines = list(DOCTRINES)[:player_count]
        st.session_state.game = Game(names, doctrines, level=level, seed=int(seed))
        st.session_state.message = ""
    if st.button(label("تشغيل 20 محاكاة", "20 simülasyon çalıştır")):
        result = simulate(20, int(seed), level)
        st.session_state.message = label(
            f"متوسط الجولات: {result['average_rounds']}",
            f"Ortalama tur: {result['average_rounds']}",
        )

st.write(st.session_state.message)
game = st.session_state.game
state = game.public_state()

col1, col2, col3, col4 = st.columns(4)
col1.metric(label("الجولة", "Tur"), state["round"])
col2.metric(label("الدور الحالي", "Mevcut tur"), state["current"] + 1)
col3.metric(label("الخطر", "Tehlike"), state["danger"])
col4.metric(label("الحالة", "Durum"), label("منتهية" if state["game_over"] else "جارية", "Bitti" if state["game_over"] else "Devam ediyor"))

if state["game_over"]:
    st.success(label(f"الفائز: {state['winners']}", f"Kazanan: {state['winners']}"))

st.subheader(label("اللاعبون", "Oyuncular"))
for player_id, player in state["players"].items():
    with st.expander(label(f"اللاعب {int(player_id) + 1}: {player['name']}", f"Oyuncu {int(player_id) + 1}: {player['name']}"), expanded=player_id == str(state["current"])):
        st.write(f"HP {player['hp']} | AP {player['ap']} | {label('درع', 'Zırh')} {player['shield']} | {label('كريدي', 'Kredi')} {player['credits']} | VP {player['vp']}")
        st.write(f"{label('حرارة', 'Isı')} {player['heat']} | {label('ضغط', 'Basınç')} {player['pressure']} | pH {player['ph']} | {label('قنابل', 'Bomba')} {player['bombs']}")
        st.write(label("اليد", "El") + ": " + ", ".join(player["hand"]))

st.subheader(label("الخريطة", "Harita"))
country_rows = []
for country_id, country in state["countries"].items():
    country_rows.append({
        label("الدولة", "Ülke"): country_id,
        label("المورد", "Kaynak"): COUNTRIES[country_id]["resource"],
        label("الحالة", "Durum"): country["hp"],
        label("المسيطر", "Kontrol"): country["controller"],
    })
st.table(country_rows)
reactor_rows = [
    {label("المفاعل", "Reaktör"): reactor_id, label("HP", "HP"): reactor["hp"], label("المسيطر", "Kontrol"): reactor["controller"]}
    for reactor_id, reactor in state["reactors"].items()
]
st.table(reactor_rows)

current = game.players[state["current"]]
if not state["game_over"]:
    st.subheader(label("الأفعال", "Eylemler"))
    action_col1, action_col2 = st.columns(2)
    with action_col1:
        if st.button(label("فعل عشوائي", "Rastgele eylem")):
            run_action(lambda: random_action(game))
        if st.button(label("إنهاء الدور", "Turü bitir")):
            run_action(lambda: game.end_turn(game.current))
    with action_col2:
        if st.button(label("تصنيع قنبلة", "Bomba yap")):
            run_action(lambda: game.craft_bomb(game.current))

    if game.market:
        market_index = st.selectbox(label("بطاقة السوق", "Pazar kartı"), list(range(len(game.market))), format_func=lambda index: game.market[index])
        if st.button(label("شراء البطاقة المحددة", "Seçili kartı al")):
            run_action(lambda: game.buy_market_card(game.current, market_index))
    resource = st.selectbox(label("مورد للشراء", "Satın alınacak kaynak"), RESOURCES)
    if st.button(label("شراء المورد", "Kaynak al")):
        run_action(lambda: game.buy_resource(game.current, resource))

    reaction_cards = [card for card in current.hand if card.startswith("reaction:")]
    if reaction_cards:
        reaction_card = st.selectbox(label("تفاعل", "Reaksiyon"), reaction_cards)
        targets = [None] + [other.id for other in game.players.values() if other.alive and other.id != current.id]
        target = st.selectbox(label("الهدف", "Hedef"), targets, format_func=lambda value: label("بدون", "Yok") if value is None else f"P{value + 1}")
        if st.button(label("تنفيذ التفاعل", "Reaksiyonu uygula")):
            run_action(lambda: game.play_reaction(game.current, reaction_card.split(":", 1)[1], target))

    destinations = COUNTRIES[current.position]["neighbors"]
    destination = st.selectbox(label("وجهة الحركة", "Hareket hedefi"), destinations)
    if st.button(label("حركة", "Hareket")):
        run_action(lambda: game.move(game.current, destination))

    enemy_countries = [country_id for country_id in destinations if game.countries[country_id].controller not in (None, current.id)]
    if enemy_countries:
        country_target = st.selectbox(label("دولة للهجوم", "Saldırılacak ülke"), enemy_countries)
        if st.button(label("هجوم دولة", "Ülkeye saldır")):
            run_action(lambda: game.attack_country(game.current, country_target))
    reactor_targets = COUNTRIES[current.position]["reactors"]
    reactor_target = st.selectbox(label("مفاعل للهجوم", "Saldırılacak reaktör"), reactor_targets)
    if st.button(label("هجوم مفاعل", "Reaktöre saldır")):
        run_action(lambda: game.attack_reactor(game.current, reactor_target))

    other_players = [other.id for other in game.players.values() if other.alive and other.id != current.id]
    if other_players and not current.doctrine_used:
        doctrine_target = st.selectbox(label("هدف قدرة العقيدة", "Doktrin gücü hedefi"), other_players, format_func=lambda value: f"P{value + 1}")
        if st.button(label("تفعيل قدرة العقيدة", "Doktrin gücünü kullan")):
            run_action(lambda: game.doctrine_power(game.current, None if current.doctrine == "DF" else doctrine_target))
    if current.bombs and other_players:
        bomb_target = st.selectbox(label("هدف القنبلة", "Bomba hedefi"), other_players, format_func=lambda value: f"P{value + 1}")
        if st.button(label("استخدام قنبلة", "Bombalayı kullan")):
            run_action(lambda: game.use_bomb(game.current, bomb_target))

st.subheader(label("السجل", "Kayıt"))
for entry in reversed(state["log"]):
    st.write(entry)

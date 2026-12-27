import csv
import random
import re
import time
from pathlib import Path
from threading import Timer


# Each rule has a pattern and a few possible replies. First match wins.
english = [
    (r"^(hi|hello|hey|sup)$", ["Hey! How's it going?", "Hi, what are you up to?"]),
    (r"how (are you|r u)", ["Pretty good, you?", "A bit tired actually. You?"]),
    (r"what('s| is) your name", ["Call me Sam. What's yours?", "Sam, how about you?"]),
    (r"\b(bot|robot|human|ai)\b", ["What gave me away? :)", "What do you think so far?"]),
    (r"\b(why|how) do you (.+)", ["What makes you think I {2}?", "Why do you ask?"]),
    (r"\bdo you (.+)", ["What about you?", "Why do you ask?"]),
    (r"\bi (can't|cannot) (.+)", ["What's stopping you?", "Have you tried to {2} before?"]),
    (r"\bi (want|need) (.+)", ["Why do you {1} {2}?", "What if you got that?"]),
    (r"\b(i am|i'm|i feel) (.+)", ["How long have you felt that way?", "What makes you say you're {2}?"]),
    (r"\bmy ([a-z']+)", ["Tell me more about your {1}.", "How do you feel about your {1}?"]),
    (r"\b(yes|yeah|yep)\b", ["Thought so. What happened next?", "How come?"]),
    (r"\b(no|nope)\b", ["Why not?", "Oh, what did I miss?"]),
    (r"\b(bye|goodbye)\b", ["See you!", "Bye, take care!"]),
]

persian = [
    (r"^(س+لا+م+|درود)$", ["سلام، چطوری؟", "سلام! چه خبر؟"]),
    (r"چه خبر|چیکارا می *کنی|داری چی *کار می *کنی", ["هیچی، یه کم دارم استراحت می‌کنم. تو چی؟", "داشتم پیامامو چک می‌کردم. تو چه خبر؟"]),
    (r"\b(خوبی|چطوری|حالت چطوره|چطوریی+)$", ["خوبم مرسی، تو چطوری؟", "یه کم خسته‌ام، تو چی؟"]),
    (r"خوبم|بد نیستم|بد نیست", ["خدا رو شکر، امروز چیکار کردی؟", "امروزت چطور گذشت؟"]),
    (r"حوصله.*سر رفت|حوصله ندارم|بی *حوصله", ["وقتی حوصله‌ت سر میره معمولا چیکار می‌کنی؟", "دوست داری راجع به چی حرف بزنیم؟"]),
    (r"اهل کجایی|کجا زندگی می *کنی", ["شیراز، تو چی؟", "شیرازم، تو کجایی؟"]),
    (r"چی می *خونی|رشته.*چیه", ["علوم کامپیوتر، تو چی؟", "کامپیوتر می‌خونم. تو هم دانشجویی؟"]),
    (r"مرسی|ممنون|دمت گرم", ["خواهش می‌کنم", "قابلی نداشت :)"]),
    (r"اسمت چیه|اسمتو بگو", ["سام، تو چی؟", "سام صدام کن. اسم تو چیه؟"]),
    (r"ربات|\bباتی\b|انسان|آدمی|هوش مصنوعی", ["خودت چی فکر می‌کنی؟", "چرا، مشکوک زدم؟ :)"]),
    (r"نمی *تونم (.+)", ["چی جلوتو گرفته؟", "قبلا هم امتحان کردی؟"]),
    (r"می *خوام (.+)", ["از کی اینو می‌خوای؟", "خب برنامه‌ات چیه؟"]),
    (r"فکر می *کنم (.+)", ["چرا این‌طور فکر می‌کنی؟", "چی شد به این نتیجه رسیدی؟"]),
    (r"استرس|نگران|ناراحت|خسته", ["چیزی شده؟", "چند وقته این حسو داری؟"]),
    (r"چرا|چطور", ["سوال خوبیه، نظر خودت چیه؟", "چی شد اینو پرسیدی؟"]),
    (r"\b(آره|بله|اره)\b", ["خب بعدش چی شد؟", "جدی؟ بیشتر بگو"]),
    (r"\b(نه|خیر)\b", ["چرا نه؟", "پس اشتباه فهمیدم؟"]),
    (r"خدا *حافظ|خدافظ|فعلا", ["فعلا، مراقب خودت باش", "خدافظ!"]),
]

topics = [
    (r"exams?|quiz|quizzes", "Which subject is it?", r"امتحان|کوییز|کوئیز", "امتحان کدوم درسه؟"),
    (r"friend\w*", "How are your friends?", r"دوستم|دوستام|رفیق", "از دوستات چه خبر؟"),
    (r"college|university|uni", "How's university going?", r"دانشگاه", "دانشگاه چطوره؟"),
    (r"projects?|homework", "What's the hardest part of the assignment?", r"پروژه|تکلیف", "کجای کار بیشتر وقت می‌گیره؟"),
    (r"movies?|films?|series", "What did you watch last?", r"فیلم|سریال", "آخرین چیزی که دیدی چی بود؟"),
    (r"music|songs?", "What's on your playlist lately?", r"آهنگ|موزیک|موسیقی", "این روزا چی گوش میدی؟"),
]


def reflect(text):
    words = {"my": "your", "me": "you", "myself": "yourself", "i": "you",
             "am": "are", "your": "my", "you": "me"}
    return " ".join(words.get(w, w) for w in text.split())


def reply(message, memory):
    text = message.lower().replace("’", "'").replace("ي", "ی").replace("ك", "ک")
    text = " ".join(text.replace("\u200c", " ").split()).strip(" .!?؟،,")
    if re.search("[آ-غف-وپچژگکی]", text):
        memory["fa"] = True
    elif re.search("[a-z]", text):
        memory["fa"] = False
    fa = memory.get("fa", False)
    ask_name = r"\b(what(?:'s| is| was) my name|remember my name|know my name|(?:اسمم|اسم من) (?:چی|یاد)|اسممو یاد)"
    if re.search(ask_name, text):
        name = memory.get("name")
        if name:
            return f"{name}، درسته؟" if fa else f"It's {name}, right?"
        return "هنوز اسمتو نگفتی، چی صدات کنم؟" if fa else "You haven't told me yet. What should I call you?"
    intro = re.search(r"\b(?:my name is|call me|اسمم|اسم من) ([^\W\d_]+)(?: هستم| هست| است| ه)?$", text)
    if intro:
        name = intro[1].title()
        memory["name"] = name
        return f"خوشبختم {name}! من سامم." if fa else f"Nice to meet you, {name}! I'm Sam."

    question = r"^(what|why|when|where|who|how|do|did|can|are|is|چرا|چطور|چی|کجا|چطوری|خوبی)\b"
    if message.rstrip().endswith(("?", "؟")) or re.search(question, text) or text.endswith(("چیه", "کجایی")):
        recent = memory.setdefault("questions", [])
        count = recent.count(text)
        memory["questions"] = recent[-5:] + [text]
        if count == 1:
            return "این رو قبلا پرسیدی، کجاشو بد گفتم؟" if fa else "You asked that earlier. Did I miss something?"
        if count > 1:
            return "یه جور دیگه می‌پرسی؟" if fa else "Could you ask that another way?"

    topic = "topic_fa" if fa else "topic_en"
    rules = persian if fa else english
    answers = ["خب؟", "مثلا چی؟", "یکم بیشتر توضیح میدی؟"] if fa else [
        "Go on...", "Can you give me an example?", "Tell me more."]

    # A new topic takes priority over an old one, even for an unmatched message.
    for en_word, en_question, fa_word, fa_question in topics:
        pattern = fa_word if fa else r"\b(" + en_word + r")\b"
        if re.search(pattern, text):
            memory[topic] = fa_question if fa else en_question
            break

    for pattern, options in rules:
        match = re.search(pattern, text)
        if match:
            parts = [match[0]] + list(match.groups())
            if not fa:
                parts = [reflect(p) for p in parts]
            answers = [s.format(*parts) for s in options]
            break
    else:
        if topic in memory:
            answers = [memory.pop(topic)]
        elif "name" in memory:
            name = memory["name"]
            answers.append(f"{name}، میشه بیشتر بگی؟" if fa else f"What do you mean, {name}?")

    if len(answers) > 1 and memory.get("last") in answers:
        answers.remove(memory["last"])
    answer = random.choice(answers)
    memory["last"] = answer
    return answer


def chat(end=None):
    memory = {}
    while True:
        msg = input("> ").strip()
        if end and time.monotonic() >= end:
            return
        if not end and msg == "/quit":
            return
        if not msg:
            continue
        answer = reply(msg, memory)
        delay = min(4, random.uniform(0.3, 0.8) + len(answer) / 18)
        time.sleep(delay)
        if end and time.monotonic() >= end:
            return
        print(answer)


def experiment():
    path = Path(__file__).with_name("results.csv")
    rows = []
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))

    # Randomize in pairs so six completed trials give three of each.
    partner = random.choice(["human", "bot"])
    if len(rows) % 2:
        partner = "bot" if rows[-1]["partner"] == "human" else "human"
    pid = f"P{len(rows) + 1:02}"
    print(pid, "Private operator screen. Partner:", partner)
    if partner == "bot":
        print("Paste each incoming message here and relay the exact reply.")
    else:
        print("Have your teammate write the replies and relay them directly.")
    input("Press Enter to start the 3-minute round. Ctrl+C cancels.")
    timer = Timer(180, print, args=["\nTime's up! Stop chatting and press Enter."])
    end = time.monotonic() + 180
    timer.start()
    try:
        if partner == "bot":
            chat(end)
        else:
            while time.monotonic() < end:
                input()
    finally:
        timer.cancel()

    guess = input("Participant's guess (human/bot): ").strip().lower()
    while guess not in ("human", "bot"):
        guess = input("Enter human or bot: ").strip().lower()
    reason = input("Reason (optional): ")
    with path.open("a", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(["id", "partner", "guess", "correct", "reason"])
        writer.writerow([pid, partner, guess, partner == guess, reason])
    print("Saved", pid)


if __name__ == "__main__":
    try:
        if input("1. Practice   2. Blind test (operator only)\n> ").strip() == "2":
            experiment()
        else:
            print("English or فارسی. Type /quit to exit.")
            chat()
    except KeyboardInterrupt:
        print("\nStopped.")

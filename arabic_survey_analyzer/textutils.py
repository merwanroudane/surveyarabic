# -*- coding: utf-8 -*-
"""
Arabic text utilities: shaping for matplotlib, normalization, tokenizing,
stopwords and a small built-in sentiment lexicon (Modern Standard Arabic).
"""

import re

import arabic_reshaper
from bidi.algorithm import get_display

_AR_RE = re.compile(r"[؀-ۿ]")
_DIACRITICS_RE = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_TOKEN_RE = re.compile(r"[؀-ۿa-zA-Z0-9]+")


def is_arabic(text):
    """True when the string contains at least one Arabic character."""
    return bool(_AR_RE.search(str(text)))


def ar(text):
    """Reshape + bidi-reorder Arabic text so matplotlib renders it correctly."""
    text = str(text)
    if not is_arabic(text):
        return text
    return get_display(arabic_reshaper.reshape(text))


def normalize_ar(text):
    """Normalize Arabic: strip diacritics/tatweel, unify alef/ya/ta-marbuta."""
    text = str(text)
    text = _DIACRITICS_RE.sub("", text)
    text = re.sub("[إأآا]", "ا", text)
    text = text.replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    text = text.replace("ة", "ه")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text):
    """Split text into Arabic/Latin word tokens."""
    return _TOKEN_RE.findall(str(text))


# -- Arabic stopwords (normalized forms) -------------------------------------
ARABIC_STOPWORDS = {normalize_ar(w) for w in """
في من الى إلى على عن مع هذا هذه ذلك تلك التي الذي الذين ان أن إن كان كانت
يكون تكون و او أو ثم لكن بل قد لقد ما لا لم لن لو اذا إذا كل بعض غير بين
عند عندما حتى منذ خلال بعد قبل فوق تحت امام أمام وراء هنا هناك هو هي هم هن
انا أنا نحن انت أنت انتم أيضا ايضا كما مثل اي أي ليس ليست به بها له لها لهم
فيه فيها منه منها عليه عليها اليه إليه التي الذي حيث لدى لدي ضمن نفس ذات
كانوا يوجد توجد فقط جدا جداً اكثر أكثر اقل أقل بشكل وقد وهو وهي ولا وما ومن
وفي وعلى والتي والذي يتم تم
""".split()}

# -- Compact MSA sentiment lexicon (normalized forms) ------------------------
_POSITIVE_WORDS = """
ممتاز ممتازه رائع رائعه جيد جيده جميل جميله مفيد مفيده سريع سريعه سهل سهله
واضح واضحه دقيق دقيقه محترم محترمه مريح مريحه نظيف نظيفه منظم منظمه متعاون
متعاونه ودود لطيف لطيفه راض راضي راضيه رضا سعيد سعيده سعاده فرح مبهر مذهل
عظيم احسن أحسن افضل أفضل تحسن تحسين تطور تطوير نجاح ناجح ناجحه فعال فعاله
كفاءه كفء جوده اتقان إتقان امان أمان ثقه موثوق مرونه مرن انجاز إنجاز التزام
ملتزم احترافي احترافيه شكرا شكر تقدير اعجبني أعجبني يعجبني حلو حلوه مميز
مميزه قوي قويه متميز متميزه استفدت استفاده إيجابي ايجابي ايجابيه مثالي
مثاليه سلس سلسه عادل عادله شفاف شفافيه حديث متطور مبتكر ابداع إبداع
""".split()

_NEGATIVE_WORDS = """
سيء سيئ سيئه رديء رديئه ضعيف ضعيفه بطيء بطيئه بطء صعب صعبه معقد معقده غامض
غامضه مزعج مزعجه ممل ممله متعب متعبه مؤسف محبط محبطه احباط إحباط فشل فاشل
فاشله مشكله مشاكل خطا خطأ اخطاء أخطاء نقص ناقص ناقصه قصور تقصير اهمال إهمال
مهمل تاخير تأخير متاخر متأخر فوضي فوضوي عشوائي عشوائيه ظلم ظالم غضب غاضب
زعل حزين حزينه حزن قلق قلقه خوف مخيف تعقيد روتين بيروقراطيه فساد غش خداع
كذب مخادع غير مرفوض رفض سلبي سلبيه تدهور تراجع خساره خسائر ضرر اضرار أضرار
عيب عيوب شكوي شكاوي تذمر استياء انزعاج ازعاج إزعاج صعوبه صعوبات عائق عوائق
حاجز حواجز مكلف غالي غاليه باهظ تلوث ضوضاء ازدحام زحام انقطاع تعطل عطل
اعطال أعطال
""".split()

POSITIVE_LEXICON = {normalize_ar(w) for w in _POSITIVE_WORDS}
NEGATIVE_LEXICON = {normalize_ar(w) for w in _NEGATIVE_WORDS}

NEGATION_WORDS = {normalize_ar(w) for w in
                  ["لا", "لم", "لن", "ليس", "ليست", "غير", "ما", "بدون", "عدم"]}

# Texts that carry no analysable content ("weak" open answers)
WEAK_ANSWERS = {normalize_ar(w) for w in [
    "لا اعرف", "لااعرف", "لا أعرف", "لا شيء", "لاشيء", "لا يوجد", "لايوجد",
    "جيد", "ممتاز", "نعم", "لا", "عادي", "بدون", "لا تعليق", "لاتعليق",
    "غير متاكد", "غير متأكد", "ربما", "ok", "good", "none", "no", "yes", "-",
    ".", "..", "...",
]}

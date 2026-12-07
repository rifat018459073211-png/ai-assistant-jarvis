"""server_lite-এর উপর স্থায়ী স্মৃতি ও 503 পুনঃচেষ্টা। চালান: python server_memory.py"""
import re
import time

import server_lite
from modules.memory import add_fact, delete_fact, list_facts

BASE_PROMPT = server_lite.SYSTEM_PROMPT
original_generate = server_lite.gemini_generate


def generate_with_retry(history: list) -> str:
    for wait in (2, 5):
        try:
            return original_generate(history)
        except RuntimeError as e:
            if not str(e).startswith("Gemini ত্রুটি 503"):
                raise
            time.sleep(wait)
    return original_generate(history)


def generate_with_memory(history: list) -> str:
    message = history[-1]["text"].strip()

    save = re.match(r"^মনে রাখো\s*[:ঃ]\s*(.+)", message, re.S)
    if save:
        fact_id = add_fact(save.group(1).strip())
        return f"মনে রাখলাম (নম্বর {fact_id})।"

    forget = re.match(r"^ভুলে যাও\s*[:ঃ]\s*(\d+)", message)
    if forget:
        if delete_fact(int(forget.group(1))):
            return "স্থায়ী তালিকা থেকে মুছে দিলাম।"
        return "এই নম্বরে কোনো তথ্য নেই।"

    if re.match(r"^(কী কী|কি কি) মনে আছে", message):
        rows = list_facts()
        if not rows:
            return "এখনো কিছু মনে রাখা হয়নি।"
        return "\n".join(f"{i}. {t}" for i, t in rows)

    facts = "\n".join(f"- {t}" for _, t in list_facts())
    server_lite.SYSTEM_PROMPT = BASE_PROMPT
    if facts:
        server_lite.SYSTEM_PROMPT += "\nব্যবহারকারীর সম্পর্কে মনে রাখা তথ্য:\n" + facts
    return generate_with_retry(history)


server_lite.gemini_generate = generate_with_memory

if __name__ == "__main__":
    server_lite.main()

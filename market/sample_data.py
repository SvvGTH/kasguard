"""Sample reviews for the demo agents. They are generated, NOT customer reviews, and the interface labels them as samples."""
import hashlib
import random

from .mission import CATEGORIES

FIRST = ["Marta", "Jonas", "Priya", "Leo", "Elena", "Marc", "Yuki", "Dev", "Chloe", "Ravi", "Nina", "Omar", "Beth", "Sam", "Noor", "Alex", "Iris",
         "Tom", "Lucas", "Amara", "Hugo", "Sofia", "Kenji", "Lena", "Mateo", "Aisha", "Felix", "Zoe", "Ivan", "Maya", "Theo", "Clara", "Nikhil", "Eva",
         "Samir", "Julia", "Diego", "Anouk", "Ben", "Lea", "Karim", "Olga", "Rami", "Ines", "Paul", "Mei", "Adam", "Rosa", "Yann", "Tara"]
LAST = "ABCDEFGHIJKLMNOPRSTVW"
COMMENTS = {
    5: ["Every finding came with proof I could reproduce.", "Clear report, fixed in one afternoon.", "Exactly the scope I signed, nothing more.",
        "Reliable, I will run it again after the next release.", "Better than our last paid audit.", "Fast and precise.", "Payment released instantly, zero friction."],
    4: ["Good report overall.", "Solid findings, a few fixes could be explained better.", "Worked well on our staging site.", "Good value."],
    3: ["Okay, but inconsistent.", "Found the basics, nothing deeper.", "Hit or miss."],
    2: ["The report was vague.", "Needed a second run.", "Below what the description promised."],
    1: ["The proofs could not be reproduced.", "Report did not match the target. I was refunded.", "Claimed a flaw that did not exist."],
}
FLAVOR = {
    "Web headers": ["The CSP advice was practical.", "HSTS finding was spot on."], "Cookies & sessions": ["Caught the missing HttpOnly flag.", "Cookie advice was concrete."],
    "Information exposure": ["The version banner finding was useful.", "Good explanation of the risk."], "Full audit": ["One report for everything, nicely prioritised.", "Great summary for management."],
}


def sample_reviews_for(title: str, category: str, quality: float, n: int):
    """Return n (rating, name, comment, days_ago) tuples, reproducible for a given title."""
    rnd = random.Random(hashlib.sha256(title.encode()).digest())
    weights = [[70, 22, 6, 2, 0], [55, 30, 10, 4, 1], [30, 35, 20, 10, 5], [8, 15, 27, 25, 25], [3, 7, 20, 30, 40]]
    w = weights[0] if quality >= 0.9 else weights[1] if quality >= 0.8 else weights[2] if quality >= 0.6 else weights[3] if quality >= 0.3 else weights[4]
    out = []
    for _ in range(n):
        rating = rnd.choices([5, 4, 3, 2, 1], weights=w)[0]
        text = rnd.choice(COMMENTS[rating])
        if rating >= 4 and rnd.random() < 0.4:
            text += " " + rnd.choice(FLAVOR.get(category, [""]))
        out.append((rating, f"{rnd.choice(FIRST)} {rnd.choice(LAST)}.", text.strip(), rnd.randint(0, 45)))
    return out

"""Turns numbers and names into the sentences in film/words.json. To add a language, add a block there."""

import re

import common

ALL = common.read_json(common.ROOT + "/film/words.json")


class Words:
    def __init__(self, language="en"):
        if language not in ALL:
            raise SystemExit(f"language: {language!r} is not in film/words.json. Available: {', '.join(ALL)}")
        self.language = language
        self.table = ALL[language]

    def fill(self, template, **values):
        """Fill {name} slots. A slot like {a:과|와} also adds a Korean particle that fits the last letter."""

        def slot(m):
            name, _, endings = m[1].partition(":")
            value = str(values[name])
            if not endings:
                return value
            after_consonant, after_vowel = endings.split("|")
            last = ord(value[-1]) - 0xAC00
            return value + (after_consonant if 0 <= last < 11172 and last % 28 else after_vowel)

        return re.sub(r"\{([^}]+)\}", slot, template)

    def count(self, n):
        words = self.table["counts"]
        return words[n] if n < len(words) else str(n)

    def plural(self, key, n, **values):
        forms = self.table[key]
        form = {0: "none", 1: "one", 2: "two"}.get(n)
        return self.fill(forms.get(form, forms["many"]), n=n, Count=self.count(n), **values)

    def say(self, key, **values):
        if "n" in values:
            values.setdefault("Count", self.count(values["n"]))
        return self.fill(self.table[key], **values)

    def title(self, name, year):
        return self.say("title", name=name, year=year) if name else self.say("titleNoName", year=year)

    def trip_number(self, n):
        ordinals = self.table["ordinals"]
        return self.say("tripNumber", Ordinal=ordinals[n - 1]) if n <= len(ordinals) else self.say("tripNumberLate", n=n)

    def months(self, a, b, key="monthRange"):
        """One month, or 'May to June'. Never a day: the film shows dates only to the month."""
        names = self.table["months"]
        key = key if key in self.table else "monthRange"
        return names[a - 1] if a == b else self.say(key, **{"from": names[a - 1], "to": names[b - 1]})

    def visit(self, place, n):
        """The second and later trips to the same place."""
        again = self.table["again"]
        return place if n == 1 else self.fill(again[min(n, 4) - 2], place=place, n=n)

    def stat(self, key, n):
        forms = self.table["stats"][key]
        return {"key": key, "n": n, "value": self.fill(forms["value"], n=n), "label": forms["one" if n == 1 else "many"]}

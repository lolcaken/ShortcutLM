"""Native JSON storage. No Match Text or number detector is used for weights."""

from v4.interface import *
import hashlib


def value(obj, key):
    return emit(
        "getvalueforkey",
        WFInput=attach(obj),
        WFDictionaryKey=fmt(key),
        WFGetDictionaryValueType="Value",
    )


def parse(text):
    return emit("detect.dictionary", WFInput=attach(text))


def count(x):
    return emit("count", Input=attach(x), WFCountType="Items")


def guard(x, n, label):
    for op in (0, 2):
        with cond(x, op, n):
            show(
                f"{label} failed. Expected {n}, got "
                + x
                + ". Reopen the original package and run Diagnostics."
            )
            emit("exit")


def vector(row, d):
    guard(count(row), 2 * d, "Numeric row length")
    return row


def numeric(row):
    return [int(c) + 100 for c in row]


def fixture():
    return {
        "four": numeric([8, 9, 75, 35]),
        "wide": numeric(range(96)),
        "nested": {"signed": -42, "decimal": 1.25},
        "version": 51,
    }


def check():
    v = vector(value(parse(txt(json.dumps(fixture()))), "four"), 2)
    y = update(v, 1, 2, update(v, 0, 2))
    guard(y, -62, "Recurrent check")
    show("Numeric check passed • -62")


def file_input():
    return emit("file.select", SelectMultiple=False)


def digest(x):
    return emit("hash", WFInput=attach(x), WFHashType="SHA256")


def matches(x, pattern):
    return emit("text.match", text=attach(x), WFMatchTextPattern=pattern)

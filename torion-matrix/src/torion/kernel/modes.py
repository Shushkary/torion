from enum import Enum


class Mode(str, Enum):
    INFORMATIONAL = "INFORMATIONAL"
    RESEARCH = "RESEARCH"
    CLINICAL = "CLINICAL"


def normalize_mode(value):
    return Mode.INFORMATIONAL if value == "PERSONAL" else Mode(value)


def clinical_allowed(mode):
    return False

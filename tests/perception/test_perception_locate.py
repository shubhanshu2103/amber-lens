import pytest

from amber_lens.perception.locate import has_label_anchor, label_boxes, locate, match_key, strict_key, value_parts
from amber_lens.perception.ocr import OcrLine, OcrWord, union_bbox
from amber_lens.perception.rules import PRINTED_LABELS
from amber_lens.schemas import BBox


def _line(index: int, *texts: str, pass_id: str = "psm11-gray") -> OcrLine:
    words = tuple(
        OcrWord(text=t, conf=90.0, bbox=BBox(x=10 + 60 * i, y=20 * index, w=50, h=15), line_key=(1, 1, index))
        for i, t in enumerate(texts)
    )
    return OcrLine(text=" ".join(texts), bbox=union_bbox([w.bbox for w in words]), words=words, pass_id=pass_id)


LINES = [
    _line(0, "MODEL", "NO.", "DIO034PCI"),
    _line(1, "VOLTS", "230/460", "AMP.7.8/3.9"),
    _line(2, "M2AA", "160", "L", "4"),
    _line(3, "Input:", "480V", "15,5A"),
    _line(4, "Output:", "400V", "18,0A"),
    _line(5, "15", "kW", "Hz", "50", pass_id="psm6-binary"),
]


def test_match_key_folds_confusables_dashes_comma_and_space() -> None:
    assert match_key("DI0034PCI") == match_key("DIO034PCI")
    assert match_key("DI0034PCI", fold=False) != match_key("DIO034PCI", fold=False)
    assert match_key("208–230/460") == match_key("208-230/460")
    assert match_key("15,5") == match_key("15.5")
    assert match_key("M2AA 160 L 4") == match_key("M2AA160L4")


def test_value_parts_strip_units_and_split_input_output() -> None:
    assert value_parts("voltage", "230/460 V") == ["230/460"]
    assert value_parts("voltage", "480 V (input) / 400 V (output)") == ["480", "400"]
    assert value_parts("rated_current", "12.8 A (compressor RLA)") == ["12.8"]
    assert value_parts("catalog_number", "R22-1/2B / 2501") == [match_key("r22-1/2b/2501")]
    assert value_parts("voltage", "V") == []


def test_strict_key_ignores_units_but_not_glyphs() -> None:
    assert strict_key("voltage", "230/460 V") == strict_key("voltage", "230/460")
    assert strict_key("model_number", "DI0034PCI") != strict_key("model_number", "DIO034PCI")


def test_locates_model_and_reports_glyph_difference() -> None:
    hit = locate("model_number", "DI0034PCI", LINES)
    assert hit.bbox == BBox(x=130, y=0, w=50, h=15)
    assert hit.ocr_text == "DIO034PCI"
    assert hit.exact is False
    assert locate("model_number", "DIO034PCI", LINES).exact is True


def test_locates_multi_word_model() -> None:
    hit = locate("model_number", "M2AA 160 L 4", LINES)
    assert hit.bbox == BBox(x=10, y=40, w=230, h=15)
    assert hit.exact is True


def test_locates_value_glued_to_its_label() -> None:
    hit = locate("rated_current", "7.8/3.9 A", LINES)
    assert hit.bbox == BBox(x=130, y=20, w=50, h=15)
    assert hit.exact is True


@pytest.mark.parametrize("field,value,printed", [
    ("voltage", "115/230V", "VOLT-115/230V"),  # #60: motor-fm-140156, label joined by a hyphen
    ("rated_current", "13.6/6.8A", "FLA-13.6/6.8A"),
])
def test_locates_a_rating_whose_label_is_joined_by_a_hyphen(field, value, printed) -> None:
    hit = locate(field, value, [_line(0, printed)])
    assert hit is not None and hit.exact is True


@pytest.mark.parametrize("field,value,printed", [
    ("model_number", "123", "ABC-123"),  # an identifier fragment never matches through a hyphen
    ("voltage", "460", "-460"),
])
def test_a_hyphen_joins_a_value_only_after_a_label_word(field, value, printed) -> None:
    hit = locate(field, value, [_line(0, "VOLTS" if field == "voltage" else "MODEL", printed)])
    assert hit is None or hit.fragment


@pytest.mark.parametrize("delta", ["Δ", "△", "∆"])  # Greek delta, triangle, increment sign
def test_every_printed_delta_compares_the_same(delta) -> None:
    assert value_parts("voltage", f"220V{delta}/380VY") == value_parts("voltage", "220VΔ/380VY")


@pytest.mark.parametrize("field,label,anchors", [
    ("model_number", "Type-Modèle-Typ", True), ("model_number", "3~Mot.", True), ("model_number", "TYPE", True),
    ("model_number", "Code", False),  # an article or order code, never the model (#68 review)
    ("catalog_number", "Code", True),
])
def test_labels_printed_on_real_plates(field, label, anchors) -> None:
    lines = [_line(0, label, "E18PH-02")]
    assert has_label_anchor(field, locate(field, "E18PH-02", lines), lines) is anchors


@pytest.mark.parametrize("printed", ["xx/V", "kW-V", "230/V"])
def test_a_split_label_needs_word_parts_on_both_sides(printed) -> None:
    lines = [_line(0, printed, "460")]
    assert not label_boxes(lines, PRINTED_LABELS["voltage"])


def test_a_serial_label_does_not_anchor_a_model() -> None:
    lines = [_line(0, "Serial-No.", "H2Y386M09896")]
    assert not has_label_anchor("model_number", locate("model_number", "H2Y386M09896", lines), lines)


def test_locates_each_part_and_unions_boxes() -> None:
    hit = locate("rated_current", "15.5 A / 18.0 A", LINES)
    assert hit.bbox == BBox(x=130, y=60, w=50, h=35)
    assert hit.ocr_text == "15,5A / 18,0A"
    assert hit.exact is True


def test_short_rating_needs_its_unit_on_the_line() -> None:
    assert locate("rated_current", "15 A", LINES) is None
    hit = locate("frequency", "50 Hz", LINES)
    assert hit is not None and hit.pass_id == "psm6-binary"


def test_invented_value_is_not_located() -> None:
    assert locate("model_number", "R22-1/2B-2501-A", LINES) is None
    assert locate("voltage", "380/400 V", LINES) is None


def test_partial_match_is_not_enough() -> None:
    assert locate("voltage", "460 V", LINES) is None
    assert locate("voltage", "480 V / 999 V", LINES) is None


def test_glued_prefix_may_be_a_folded_label_but_never_another_number() -> None:
    lines = [_line(0, "CAT.NO.HHI150-12"), _line(1, "Input:480V15,5A")]
    assert locate("catalog_number", "HHI150-12", lines).exact is True
    assert locate("rated_current", "15.5 A", lines) is None

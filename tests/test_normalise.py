from cleanlist.normalise import normalise_company, normalise_email, normalise_name, normalise_phone


def test_email_is_lowercased_trimmed_and_untagged():
    assert normalise_email("  Anna.OBrien+events@Northfield.example ") == "anna.obrien@northfield.example"
    assert normalise_email("not an email") == ""
    assert normalise_email(None) == ""


def test_phone_formats_all_reduce_to_the_same_digits():
    expected = "447700900123"
    for value in ["07700 900123", "+44 7700 900123", "0044 7700 900123", "(07700) 900-123"]:
        assert normalise_phone(value) == expected
    assert normalise_phone("") == ""


def test_name_and_company_cleanup():
    assert normalise_name("  Anna   O'Brien ") == "anna obrien"
    assert normalise_company("Northfield Ltd.") == normalise_company("northfield limited") == "northfield"

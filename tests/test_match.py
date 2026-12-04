from cleanlist.match import Contact, dedupe, group_duplicates, match_reason, merge_consent


def c(contact_id, **kwargs):
    return Contact(contact_id=contact_id, **kwargs)


def test_match_on_email_ignores_case_and_tags():
    a = c("1", email="anna@x.example")
    b = c("2", email="Anna+news@X.example")
    assert match_reason(a, b) == "email"


def test_match_on_phone_across_formats():
    assert match_reason(c("1", phone="07700 900123"), c("2", phone="+44 7700 900123")) == "phone"


def test_similar_name_needs_the_same_company():
    same = match_reason(c("1", name="Chloe Mensah", company="Lakeside GP"),
                        c("2", name="Chloe Mensa", company="Lakeside GP Ltd"))
    different = match_reason(c("1", name="Daniel Reid", company="Reid and Co"),
                             c("2", name="Daniel Reid", company="Other Firm"))
    assert same == "name+company" and different is None


def test_blank_fields_never_match_each_other():
    assert match_reason(c("1", name="A"), c("2", name="B")) is None


def test_matches_chain_into_one_group():
    # 1 and 2 share an email, 2 and 3 share a phone, 1 and 3 share nothing directly.
    contacts = [
        c("1", email="a@x.example"),
        c("2", email="a@x.example", phone="07700 900123"),
        c("3", phone="+44 7700 900123"),
        c("4", email="someone.else@y.example"),
    ]
    sizes = sorted(len(members) for members, _ in group_duplicates(contacts))
    assert sizes == [1, 3]


def test_consent_is_cautious():
    assert merge_consent(["yes", "", "no"]) == "no"
    assert merge_consent(["", "yes"]) == "yes"
    assert merge_consent(["", ""]) == ""


def test_merge_keeps_history_and_earliest_values():
    merged = dedupe([
        c("2", name="Anna OBrien", email="anna+events@x.example", source="newsletter", created="2026-02-03", consent="yes"),
        c("1", name="Anna O'Brien", email="anna@x.example", phone="07700 900123", source="webinar", created="2026-01-12"),
    ])
    assert len(merged) == 1
    record = merged[0]
    assert record.source_ids == ["1", "2"] and record.sources == ["newsletter", "webinar"]
    assert record.first_seen == "2026-01-12" and record.email == "anna@x.example"
    assert record.phone == "447700900123" and record.consent == "yes" and record.matched_on == ["email"]

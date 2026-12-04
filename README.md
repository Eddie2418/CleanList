# CleanList

**One person, one record.** CleanList finds and merges duplicate contacts before
they reach a CRM.

## 01 Curiosity

This project began with a question. How does one person become three records?

The same person often arrives in a CRM three times. Once from a webinar sign
up, once from a newsletter form and once from a sales call. They get three
copies of every email, the reporting counts them three times, and if one of
those records says "do not contact" the other two ignore it.

I ran into this while setting up CRM and email platforms for client businesses.

## 02 Conceptualisation

To me a contact list is a narrative about real people, and duplicates make that
narrative untrue.

I imagined a system with one purpose. Decide which records are the same person,
merge them into one, keep the history of where each one came from, and take the
most cautious consent answer. Respect for the person on the other end should be
part of the logic, not an afterthought.

## 03 Architecture

1. Read contacts from a CSV export.
2. Normalise emails, phone numbers, names and company names so that different formats compare as equal.
3. Match records on email, then phone, then a similar name at the same company.
4. Group matches with a union find, so if A matches B and B matches C, all three become one contact.
5. Merge each group, keeping the earliest values and every source.
6. Store raw and merged contacts in SQLite so the result can be checked with SQL.

| File | Purpose |
| --- | --- |
| `cleanlist/normalise.py` | Cleaning emails, phones, names and companies |
| `cleanlist/match.py` | The matching rules, the grouping and the merge |
| `cleanlist/store.py` | Reading the CSV and the SQLite tables |
| `cleanlist/__main__.py` | The command line |

### Matching rules

| Rule | Example | Why |
| --- | --- | --- |
| Same email | `Anna+events@X.com` and `anna@x.com` | Case, spaces and `+tags` are ignored |
| Same phone | `07700 900123` and `+44 7700 900123` | Both become `447700900123` |
| Similar name and same company | `Chloe Mensah` and `Chloe Mensa` at Lakeside GP | A name alone is not enough to merge two people |

Two people called Daniel Reid at different companies stay separate.

### Consent

If any record in a group says no, the merged contact is suppressed. If none
says yes, consent stays unknown and the contact is not counted as emailable.
A merge should never turn a "no" into a "yes".

## 04 Execution

```bash
python -m cleanlist data/sample_contacts.csv --db contacts.db --out clean.csv
```

Output:

```
10 records in, 6 unique contacts out (4 duplicates merged).
Can be emailed: 4. Suppressed because someone said no: 1.
Unique contacts by source: newsletter 3, referral 1, sales_call 2, webinar 4
  merged C001 + C002 + C003 on email, phone -> Anna O'Brien
  merged C004 + C005 on phone -> Benjamin Carter
  merged C006 + C007 on name+company -> Chloe Mensah
```

It uses only the Python standard library, so there is nothing to install.

### Checking the result with SQL

```sql
-- Which contacts came from more than one source?
SELECT c.name, COUNT(*) AS records, GROUP_CONCAT(s.source) AS sources
FROM contacts c JOIN contact_sources s ON s.contact_id = c.id
GROUP BY c.id HAVING COUNT(*) > 1;

-- Who can we email?
SELECT name, email FROM contacts WHERE consent = 'yes' AND email != '';
```

### Tests

```bash
pip install pytest
python -m pytest
```

The tests run on every push through GitHub Actions.

## 05 Reflection

The matching was an exercise in precision. The consent rule was an exercise in
intention. Writing it taught me that a merge is a decision about a person, so
the cautious answer has to win.

The limits are real and worth naming.

- It compares every pair of records, which is fine for thousands of contacts and too slow for millions. Blocking on email domain or postcode would be the next step.
- Phone numbers without a country code are assumed to be UK numbers.
- The name threshold is a judgement call. Review the `name+company` merges before trusting them on your own data.

The sample data in this repository is invented. It contains no real people.

*Imagination, engineered.*

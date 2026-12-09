# Language Review Sheets

One spreadsheet per language for a native speaker to check the app's wording: Nigerian Pidgin, Hausa, Yoruba and Igbo. Open the CSV file in Excel or Google Sheets.

| File | Language |
|---|---|
| [`pcm-nigerian-pidgin.csv`](pcm-nigerian-pidgin.csv) | Nigerian Pidgin |
| [`ha-hausa.csv`](ha-hausa.csv) | Hausa |
| [`yo-yoruba.csv`](yo-yoruba.csv) | Yoruba |
| [`ig-igbo.csv`](ig-igbo.csv) | Igbo |

## How to review

Each row has the English text and the current translation. For each row:

- put **yes** in "correct (yes/no)" if it is right and natural,
- otherwise put **no** and write a better version in "better wording",
- use "note" for anything else, for example "this word means something rude in Kano".

Leave words in curly brackets, such as `{count}` or `{name}`, exactly as they are. The app fills them in.

## Where to start

Rows are sorted by how much harm a bad translation could do. If time is short, stop after priority 1.

| Priority | What it covers | Rows |
|---|---|---|
| 0 phone | SMS and USSD menus, keywords and replies. These go to people on basic phones, often in a hurry | 31 |
| 1 public | Citizen pages, the rumour check, privacy notice, status page | 424 |
| 2 observer | Screens observers use on polling day | 835 |

Phone text must stay short: menus and labels are limited by the SMS gateway, so keep a better wording about as short as the current one.

## Also check

The words the system treats as signs of danger (weapons, violence, injury), in [`backend/reports/danger.py`](../../../backend/reports/danger.py) once that change is merged. For each word, say whether it is right and whether it has another everyday meaning that would cause false alarms. For example, Hausa *kashe* can mean "switch off" as well as "kill".

## Regenerate the sheets

After the translations change, run from the repository root:

```bash
python3 scripts/language-review-sheets.py
```

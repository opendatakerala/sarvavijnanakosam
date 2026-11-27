# Sarvavijnanakosam
Index Repo for Sarvavijnanakosam and others publications by the State Institute of Encyclopaedic Publications under the Department of Cultural Affairs, Government of Kerala, India

Live site: https://opendatakerala.org/sarvavijnanakosam/

# Index
Titile Index Data Scrapped from [പ്രസിദ്ധീകരണങ്ങള്‍/സര്‍വവിജ്ഞാനകോശം-ഹോം](https://sarva.kerala.gov.in/ml/പ്രസിദ്ധീകരണങ്ങള്‍/സര്‍വവിജ്ഞാനകോശം-ഹോം/) – see `Sarvavijnanakosam.csv`.

# Idea
On 25 March 2024, Manoj Karingamadathil have a [interaction section at Kerala State Institute of Encyclopaedic Publications Staff's on topic "ഓൺലൈൻ വിജ്ഞാനകോശ മേഖലയിലെ നൂതന പ്രവണതകളും സാധ്യതകളും"](https://twitter.com/manojkmohan/status/1772080529329823971). Sarvavijnanakosam now uses very old instance of [MediaWiki (Ver 1.14.0)](http://web-edition.sarvavijnanakosam.gov.in/index.php?title=Special:Version) facing multiple issues with search dificulties. For convicing them the possibilites we just quickly maid a demo with a better mvp search interface from a CSV file and deployment using github pages, and papaparse and  html/javascript. The original demo is kept as [`old-search.html`](old-search.html).

# Static mirror
The web edition (web-edition.sarvavijnanakosam.gov.in) is now offline. This repo
now also hosts a static, mobile-friendly copy built from the Sarvavijnanakosam text in the
[SMC Corpus](https://gitlab.com/smc/corpus/-/tree/master/text/sarvavijnanakosam?ref_type=heads).

| Path | Contents |
|---|---|
| `index.html` | Search (Malayalam, Manglish transliteration, English names), volume list, random article |
| `a/<slug>.html` | 6,036 articles rendered from wikitext |
| `v/01.html … v/16.html` | Every title in each volume (15,659 index entries) |
| `c/` | 108 category pages |
| `data/index.json` | Search index |
| `assets/` | CSS, JS, Manjari font (SIL OFL), logo, banner |
| `build/` | Build script that generates all of the above |
| `old-search.html` | The original 2024 search demo |
| `.nojekyll` | Tells GitHub Pages to serve the files as they are (do not delete) |

Old MediaWiki links keep working through `index.html?title=<തലക്കെട്ട്>`, which redirects to the article.

## Atomic chillu handling
All text (titles, article bodies, search index and the reader's search query) goes
through the conversion used by the [NScience Online Chillu Converter](https://www.nscience.in/p/chillu-convertor.html):
consonant + virama + ZWJ → atomic chillu (ൺ ൻ ർ ൽ ൾ ൿ). Two extra steps: Unicode
NFC normalisation, and legacy `ന്‍റ` → `ന്റ` (the standard encoding of the nta conjunct).
Search also ignores ZWJ/ZWNJ and letter case.

## Rebuild
```
python3 build/build.py <corpus>/pages Sarvavijnanakosam.csv site
```
Then copy the contents of `site/` to the repo root. Needs Python 3 only (standard library).

## Known gaps
* 2,426 files in the text backup are empty, and about 7,000 index titles have no
  backup file. These titles still appear in search and volume lists, marked "ലേഖനം ലഭ്യമല്ല".
* Images were not in the backup. Captions are kept as placeholders.
* `<math>` formulas are shown as TeX source.

# Credits
An OpenDataKerala Initiative
Data Scrapping and Idea Concept – Manoj Karingamadathil
Code and Design – Akshay S Dinesh
Data Source – [SMC Corpus](https://gitlab.com/smc/corpus/-/tree/master/text/sarvavijnanakosam?ref_type=heads)
Font – Manjari by Swathanthra Malayalam Computing (SIL Open Font License)

# License
Index data (`Sarvavijnanakosam.csv`) under CC-0 License (see `LICENSE`).
Article content: GNU FDL (State Institute of Encyclopaedic Publications, Govt. of Kerala).

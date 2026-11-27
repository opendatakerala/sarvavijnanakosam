# Sarvavijnanakosam – static mirror

A static, mobile-friendly copy of the Sarvavijnanakosam web edition
(web-edition.sarvavijnanakosam.gov.in, now offline), built from the Sarvavijnanakosam text in the
[SMC Corpus](https://gitlab.com/smc/corpus/-/tree/master/text/sarvavijnanakosam?ref_type=heads). Intended for https://opendatakerala.org/sarvavijnanakosam/

## What is in `site/`

| Path | Contents |
|---|---|
| `index.html` | Search (Malayalam, Manglish transliteration, English names), volume list, random article |
| `a/<slug>.html` | 6,036 articles rendered from wikitext |
| `v/01.html … v/16.html` | Every title in each volume (15,659 index entries) |
| `c/` | 108 category pages |
| `data/index.json` | Search index |
| `assets/` | CSS, JS, Manjari font (SIL OFL), logo, banner |

All pages use relative links, so the folder works under any sub-path.
Old MediaWiki links keep working through `index.html?title=<തലക്കെട്ട്>`,
which redirects to the article.


## Rebuild

```
python3 build/build.py <backup>/pages Sarvavijnanakosam.csv site
```

Needs Python 3 only (standard library).

## Known gaps

* 2,426 files in the backup are empty, and about 7,000 index titles have no
  backup file. These titles still appear in search and volume lists, marked
  "ലേഖനം ലഭ്യമല്ല".
* Images were not in the backup. Captions are kept as placeholders.
* `<math>` formulas are shown as TeX source.

An OpenDataKerala Initiative. Idea Concept – Manoj Karingamadathil. Code and Design – Akshay S Dinesh.

Content: GNU FDL (State Institute of Encyclopaedic Publications, Govt. of Kerala).
Font: Manjari by Swathanthra Malayalam Computing, SIL Open Font License.

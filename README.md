# fiqhboard-data

The data of [fiqhboard](https://github.com/bayramkotan/fiqhboard): the four Sunni schools side by side, one
question per row, every position in its school's own terms, with its source and its evidence.

> Every position gives its work, the volume and page of a named edition (works.json) and the passage itself (`quote`);
> 135 of the 136 are `reviewed` — read in the text and found to say what the cell says. For learning, not fatwa.

## Use it

```bash
pip install fiqhboard
git clone https://github.com/bayramkotan/fiqhboard-data
fqb validate fiqhboard-data
fqb config data.folder fiqhboard-data      # the window and the command line now read this clone
```

A full copy stands on Hugging Face, the same folders and files:
[huggingface.co/datasets/fiqhboard/fiqhboard-data](https://huggingface.co/datasets/fiqhboard/fiqhboard-data)
(made with `python tools/publish_hf.py .` after each push, as the openislamicrepo, openworldrepo and isnady data are).

## How fiqhboard reads it

Every copy of fiqhboard (0.0.7 and later) downloads this data into its own data folder, as isnady does: from
`https://raw.githubusercontent.com/kotan-tech/fiqhboard-data/main/` (this repository's Kotan Tech mirror), else from
`https://fiqhboard.com/data/`. `manifest.json` lists every file the application reads with its SHA-256; only the files
that changed are fetched, and the new set must pass the validator before it replaces the old one. After a change,
run `fqb data manifest .` — the check on every push fails while manifest.json is out of date.

## The format (format 1)

```text
catalog.json                 format, status, the four schools, the bases, the topic and diagram files
works.json                   the books positions are taken from (author, death year, hijri)
evidence.json                verses, hadith (references as in isnady: bukhari:1), reports, principles
terms/general.json           every term: transliteration, Arabic, root, kind, a general definition, related terms
terms/<school>.json          the terms a school uses, each with that school's own definition
topics/<section>/<id>.json   a topic: its questions, each with the four positions
diagrams/<id>.json           a decision diagram: one tree per school
scholars.json                the scholars behind the schools: teachers, students, meetings, each link quoted from al-Dhahabi's Siyar
```

## The sources (the texts themselves)

`sources/` holds the full Arabic text of every work in works.json, taken from the
[Open Islamic Repo](https://openislamicrepo.com) ([github.com/openislamicrepo/openislamicrepo](https://github.com/openislamicrepo/openislamicrepo)),
which keeps each text byte for byte with where it came from — these came there from OpenITI's release `v2025.1.9` —
unchanged: one printed edition per work, the one the volume and page of a position refer to. The texts keep the
edition's page breaks (`PageV02P135` closes page 135 of volume 2), so a position can be checked against its page.
`python tools/fetch_sources.py` downloads them from the Open Islamic Repo at a pinned commit (OpenITI's release only
if the repo cannot be reached); sources/sources.json records each one's Open Islamic Repo id and page (`oir`,
`oir_url`), its file there (`oir_text`, `oir_commit`), its first source (`openiti`) and its SHA-256.

| Work | | Publisher | Edition | Vols | Pages | File in the Open Islamic Repo | OIR |
|---|---|---|---|---|---|---|---|
| `quduri` | al-Qudūrī, *al-Mukhtaṣar* | دار الكتب العلمية | الأولى، 1418ه - 1997م | 1 | 238 | [0428AbuHusaynQuduri.Mukhtasar.Sham19Y0124336-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0428/0428AbuHusaynQuduri.Mukhtasar.Sham19Y0124336-ara1) | [oir-000053](https://openislamicrepo.com/oir-000053) |
| `hidaya` | al-Marghīnānī, *al-Hidāya* | دار احياء التراث العربي - بيروت - لبنان | — | 4 | 1,238 | [0593BurhanDinFarghaniMarghinani.HidayaFiSharhBidaya.Shamela0011820-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0593/0593BurhanDinFarghaniMarghinani.HidayaFiSharhBidaya.Shamela0011820-ara1) | [oir-000074](https://openislamicrepo.com/oir-000074) |
| `radd` | Ibn ʿĀbidīn, *Radd al-Muḥtār* | دار الفكر-بيروت | الثانية، 1412هـ - 1992م | 6 | 4,258 | [1252IbnCabidinDimashqi.RaddMukhtar.Shamela0021613-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/1252/1252IbnCabidinDimashqi.RaddMukhtar.Shamela0021613-ara1) | [oir-006573](https://openislamicrepo.com/oir-006573) |
| `khalil` | Khalīl ibn Isḥāq, *al-Mukhtaṣar* | دار الحديث/القاهرة | الأولى، 1426هـ/2005مـ | 1 | 335 | [0767KhalilIbnIshaq.MukhtasarKhalil.Shamela0011355-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0767/0767KhalilIbnIshaq.MukhtasarKhalil.Shamela0011355-ara1) | [oir-004678](https://openislamicrepo.com/oir-004678) |
| `sharh_kabir` | al-Dardīr, *al-Sharḥ al-Kabīr* | دار الفكر | — | 4 | 2,130 | [1201AhmadDardirAbuBarakat.SharhKabir.JK000193-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/1201/1201AhmadDardirAbuBarakat.SharhKabir.JK000193-ara1) | [oir-006411](https://openislamicrepo.com/oir-006411) |
| `kharashi` | al-Kharashī, *Sharḥ Mukhtaṣar Khalīl* | دار الفكر للطباعة، بيروت | — | 8 | 2,295 | [1101IbnCabdAllahKharshi.SharhMukhtasarSayyidiKhalil.Shamela0000091-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/1101/1101IbnCabdAllahKharshi.SharhMukhtasarSayyidiKhalil.Shamela0000091-ara1) | [oir-006193](https://openislamicrepo.com/oir-006193) |
| `minhaj` | al-Nawawī, *Minhāj al-Ṭālibīn* | دار الفكر | الأولى، 1425هـ/2005م | 1 | 407 | [0676Nawawi.MinhajTalibin.Shamela0012096-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0676/0676Nawawi.MinhajTalibin.Shamela0012096-ara1) | [oir-000088](https://openislamicrepo.com/oir-000088) |
| `tuhfa` | Ibn Ḥajar al-Haytamī, *Tuḥfat al-Muḥtāj* | المكتبة التجارية الكبرى بمصر لصاحبها مصطفى محمد | بدون طبعة | 10 | 4,675 | [0974IbnHajarHaytami.TuhfatMuhtaj.Shamela0009059BK1-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0974/0974IbnHajarHaytami.TuhfatMuhtaj.Shamela0009059BK1-ara1) | [oir-000115](https://openislamicrepo.com/oir-000115) |
| `umda` | Ibn Qudāma, *ʿUmdat al-Fiqh* | المكتبة العصرية | 1425هـ - 2004م | 1 | 284 | [0620IbnQudamaMaqdisi.CumdatFiqh.Shamela0011315-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0620/0620IbnQudamaMaqdisi.CumdatFiqh.Shamela0011315-ara1) | [oir-003469](https://openislamicrepo.com/oir-003469) |
| `kashshaf` | al-Buhūtī, *Kashshāf al-Qināʿ* | دار الكتب العلمية | — | 6 | 3,211 | [1051IbnYunusBuhutiHanbali.KashshafQinac.Shamela0021642-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/1051/1051IbnYunusBuhutiHanbali.KashshafQinac.Shamela0021642-ara1) | [oir-006058](https://openislamicrepo.com/oir-006058) |
| `bidaya` | Ibn Rushd, *Bidāyat al-Mujtahid* | دار الحديث - القاهرة | بدون طبعة | 4 | 946 | [0595IbnRushdHafid.BidayatMujtahid.Shamela0021739-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0595/0595IbnRushdHafid.BidayatMujtahid.Shamela0021739-ara1) | [oir-000075](https://openislamicrepo.com/oir-000075) |
| `mughni` | Ibn Qudāma, *al-Mughnī* | مكتبة القاهرة | بدون طبعة | 10 | 5,010 | [0620IbnQudamaMaqdisi.Mughni.Shamela0008463-ara1](https://github.com/openislamicrepo/openislamicrepo/blob/fb4fc65ec3111a11ba7cb92520c1b7f891e7f9f7/text/openiti/0620/0620IbnQudamaMaqdisi.Mughni.Shamela0008463-ara1) | [oir-000078](https://openislamicrepo.com/oir-000078) |

```bash
python tools/fetch_sources.py            # fetch a new or changed text (git sparse checkout: only these files)
python tools/fetch_sources.py --check    # every text in place, byte for byte (SHA-256 in sources/sources.json)
python tools/locate.py kashshaf "النية"   # where a phrase is: volume/page and the text around it
python tools/locate.py all "لا صلاة لمن لم يقرأ"
```

A position becomes `reviewed` when its sentence is found in the work this way: its `vol` (for a work in several
volumes) and `page` are filled in and the passage goes into `quote`, as the edition prints it. The texts are the editions' and OpenITI's work: cite OpenITI (Romanov, Maxim, and Masoumeh Seydi, *OpenITI: A
Machine-Readable Corpus of Islamicate Texts*, Zenodo, [doi:10.5281/zenodo.3082463](https://doi.org/10.5281/zenodo.3082463))
and see the release there for its terms of use.

## The rules (a pull request that breaks one does not pass)

1. Every row is a question every school can answer; colours and agreement come only from its answer.
2. A position uses its own school's term — terms are never mapped from one school onto another; a ruling of
   obligation (taklīfī) is kept apart from a declaratory one (waḍʿī).
3. The relied-upon view first, named the school's way (al-muftā bihi, al-mashhūr, al-aṣaḥḥ, al-madhhab); other
   views under it.
4. No ruling without a source. A position marked `reviewed` gives the work, the volume and the page.
5. The agreement of the four schools is not ijmāʿ; ijmāʿ is given only attributed to the source that claims it.
6. Diagrams are for learning, not fatwa.

Modern works under copyright are cited, never quoted.

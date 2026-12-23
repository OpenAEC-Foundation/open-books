# Constructie van gebouwen · Prof. J.G. Wattjes

[Alle tien delen in de lokale editor](http://127.0.0.1:8765/wattjes/reeks/) · [Offline lezen](reeks/index.html) · [Controle per deel](reeks/controle.md)

Open `wattjes/reeks/index.html` in een browser om de boeken zonder server te lezen. Kies voor redactie en het uitsnijden van tekeningen de lokale editor. Start deze zo nodig vanuit de hoofdmap van Open Books met `python3 -B Python/wattjes_editor.py`. De server luistert alleen op 127.0.0.1.

## Lezen en bewerken in de reeks

- Het zoekveld doorzoekt de werktekst van alle tien delen. De resultaten verwijzen naar de gedrukte bladzijde. Het menu **Inhoud** geeft toegang tot de hoofdstukken, paragrafen, omslag en platen. In het vak **Blz.** kun je ook een scancode invoeren, bijvoorbeeld `027L` voor de linkerhelft van scan 027.
- **Naast elkaar** toont beeld en tekst. **Scan** behoudt papier, foto’s en oorspronkelijke opmaak. **Vector** toont de inktcontouren op hetzelfde formaat. Kies **Spread** voor de volledige opname inclusief de vouw. Gebruik de pijlen om te bladeren en **↻** om de afbeelding te draaien.
- Selecteer tekst en kies **Bewerk**. Dubbelklik op een herkend bijschrift om het direct te selecteren. Pas de tekst zelf aan of voer een opdracht in, zoals *Herstel alleen de OCR-fouten. Laat alle maatgetallen en de oorspronkelijke spelling staan.* Met **Voorstel** stuur je de selectie of de volledige bladzijde en de opdracht via de aangemelde Codex CLI naar het model. **Overnemen** wijzigt het concept. **Opslaan** schrijft de werktekst en de leesversie op schijf.
- **↓ SVG** downloadt de vectorversie van de hele scan. Kies **Uitsnede** en sleep een kader om één tekening als SVG te bewaren. Een uitsnede volgt de oriëntatie van het bronbestand. De paden zijn getraceerde drukcontouren. Maatlijnen en letters in de tekening zijn grafisch, de bijschriften staan ook in de werktekst. Voor een foto en voor controle van fijne details gebruik je **PNG**.
- De drie uitvouwplaten uit deel X zijn ook als samengevoegde SVG beschikbaar. Open het [Engelsche kapspant](reeks/platen/10-1.svg), het [boogspant van de Goederenbeurs](reeks/platen/10-2.svg) of de [overkapping van station Keulen](reeks/platen/10-3.svg). De zeven afzonderlijke bronopnamen blijven beschikbaar. De samenvoegingen kunnen plaatselijk afwijken bij vouwen en aansluitingen.
- De lokale PDF-knop verschijnt wanneer het bijbehorende facsimile in `output/pdf/wattjes` staat. Het PDF-bestand is een momentopname met één scan per pagina en een onzichtbare zoeklaag. Voor het facsimile is het beeld gecomprimeerd. De PNG-bronnen blijven ongewijzigd.

## Bronnen en kwaliteit

De scans zijn leidend voor de oorspronkelijke bladspiegel. De digitale tekst past zich aan het scherm aan. Maten, formules, kleine bijschriften, de leesvolgorde tussen figuren en handgetekende opschriften vragen soms nog controle. De tweede Nederlandse OCR-ronde controleert verdachte regels. De automatische correcties zijn aangevuld met overgenomen titelbladen, inhoudsopgaven en nagelezen bijschriften. Dit is een werkuitgave.

In deel III ontbreekt het bladpaar 64–65 tussen scans 040 en 041. In V en X staan dubbele opnamen die in de lezer apart zijn gemarkeerd. De zoekresultaten tellen die één keer mee.

## Bestanden en herbouw

De bewerkbare bronnen staan in `reeks/tekst`. Voor deel I verwijzen het voorwoord en de gedrukte bladzijden naar de bestaande hoofdstukbestanden in `deel-01`. Beide lezers gebruiken dezelfde tekst. Behoud de bladkoppen en scanlinks. Voer na handmatige wijzigingen eerst `python3 -B Python/wattjes.py` en daarna `python3 -B Python/wattjes_reeks.py` uit. Deze stap synchroniseert ook bewerkte pagina’s voordat je een nieuw OCR-resultaat verwerkt.

Voor de volgende stappen zijn Python 3.10+, NumPy, OpenCV, Tesseract met Nederlandse taaldata, Potrace en librsvg nodig. Gebruik voor de tweede ronde de map met `nld.traineddata` uit tessdata_best. De PDF-export gebruikt ReportLab en DejaVu Serif. De controle gebruikt PyMuPDF. De tijdelijke herkenningsbestanden in `output/wattjes` en PDF’s worden lokaal bewaard buiten Git. De scripts voor OCR en vectoren slaan al gemaakte bestanden over.

```sh
export OMP_THREAD_LIMIT=1
python3 -B Python/wattjes_scans.py --jobs 6
python3 -B Python/wattjes_regelproef.py --model "$HOME/.local/share/wattjes/best" --jobs 3
python3 -B Python/wattjes_bijschriften.py --jobs 2
python3 -B Python/wattjes_vector.py --jobs 3
python3 -B Python/wattjes_vector.py --figuren
python3 -B Python/wattjes_vignetten.py
python3 -B Python/wattjes_platen.py
python3 -B Python/wattjes_uitgave.py
python3 -B Python/wattjes_beeldproef.py
python3 -B Python/wattjes_pdf.py
python3 -B Python/wattjes_controle.py --beelden --pdf
```

Op deze computer staan de extra programma’s en taaldata onder `~/.local/share/wattjes`. Laad ze in Bash met `source "$HOME/.local/share/wattjes/env.sh"` en gebruik voor deze stappen `"$pys"` in plaats van `python3`. De lokale editor heeft alleen Python en voor voorstellen de Codex CLI nodig.

## Afzonderlijke boekopmaak van deel I


[Deel 1 openen](deel-01/index.html) · [Voorwoorden](deel-01/00.md) · [Inhoudsopgave](deel-01/inhoud.json)

De afzonderlijke boekuitgave volgt de tweede, verbeterde en vermeerderde uitgave van *Muren en aangebouwde schoorsteenen*, uitgegeven door N.V. Uitgevers-Maatschappij „Kosmos” in Amsterdam. De beide voorwoorden en de gedrukte bladzijden 1–263 zijn opgenomen. De titels en nummering van de 31 paragrafen volgen de gedrukte inhoudsopgave op scans 008 en 009. Het boek zelf wijkt daar soms van af. De omslag, titelbladen, advertenties en schutbladen blijven in de bronmap.

### Lezen en bewerken

Open voor lezen zonder server het bestand `deel-01/index.html`. Voor bewerken en opslaan start je vanuit de hoofdmap van Open Books de lokale editor met `python3 -B Python/wattjes_editor.py`. Open daarna [het boek op deze computer](http://127.0.0.1:8765/wattjes/deel-01/).

- **Boek** toont de opnieuw gezette editie. Selecteer een passage binnen één bronbladzijde en kies **Bewerk** om de passage in de editor te openen. Dubbelklikken op een woord werkt ook. Het onderaan vermelde bronnummer blijft hetzelfde als de tekst door een grotere letter doorschuift.
- **Scan** toont de oorspronkelijke bladzijde met foto's en tekeningen. Klik op een herkende regel om die tekst te selecteren. Kies **Bewerk** als de regel geen koppeling heeft. **Hele scan** toont het volledige bronbestand.
- **Tekst** toont de bewerkbare editie naast de scan. Gebruik de inhoudsopgave, de pijltjestoetsen of een gedrukt paginanummer. De zoekfunctie telt bladzijden. Met Enter ga je naar de volgende treffer.
- **Bewerk** opent de tekst van de huidige bladzijde. Typ zelf of selecteer een passage, geef een opdracht en klik op **Maak voorstel**. Zonder selectie geldt de opdracht voor de hele bladzijde. De lokale Codex CLI moet aangemeld zijn. Alleen bij deze actie worden de opdracht en de gekozen tekst aan Codex aangeboden.
- **Opslaan** werkt het hoofdstuk in Markdown en de leesversie bij. **Herstel** zet de tekst terug naar de laatst opgeslagen versie. De oorspronkelijke scan blijft altijd intact.

Deze werkversie bevat OCR-fouten. Vooral maatvoering, kolommen, bijschriften en woorden rondom tekeningen vragen controle. Bij de eerste correctieronde zijn onder meer de openingstekst en enkele gedraaide bijschriften nagekeken. De oude spelling blijft behouden. Lees de gedrukte bron na voor je citeert.

## Boekopmaak en afdrukken

De proef volgt het voorbeeld van de [lezer van Didache](https://didache.nl/lezen/didache/). Kies een hoofdstuk of het volledige boek. Het paneel **Opmaak** bevat de papierformaten B5 en A5, het lettertype, de grootte, de regelafstand en de marges. De binnen- en buitenmarge wisselen per bladzijde. Op een smal scherm staat **Opmaak** boven het boek. Instellingen blijven per browser bewaard.

De figuren 1 tot en met 52 van hoofdstuk I en 53a tot en met 197 van hoofdstuk II komen uit de oorspronkelijke scans. Kies **Figuren I en II** om alleen deze uitsneden te tonen. **Figuren en bronplaten** voegt voor hoofdstuk III en verder ook oorspronkelijke bladzijden toe. Die bevatten soms de gedrukte tekst.

### Hoofdstuk II · Het matenplan en de steenverbanden

[Open in de lokale editor](http://127.0.0.1:8765/wattjes/deel-01/?hoofdstuk=2#34) · [Bewerkbare transcriptie](deel-01/02.md) · [Beelduitsneden](deel-01/tekeningen.json)

De 49 bronbladzijden zijn opnieuw herkend met afgeschermde illustraties. Bij de correctie zijn de oude spelling en de vaktermen behouden. Afgebroken woorden staan bij de bladzijde waarop het woord begint. In **Boek** lopen zinnen door over de bladgrens. In **Tekst** en **Bewerk** blijft de bladindeling zichtbaar.

Alle 150 genummerde figuren hebben een selecteerbaar bijschrift. Figuur 78 bestaat uit twee uitsneden met één bijschrift. Klik op een tekening of foto om de details te bekijken. Met Escape sluit je de vergroting. De 143 lijntekeningen zijn in de vergroting ook als SVG beschikbaar. De zeven foto’s blijven in de scan. De schaal in het bijschrift geldt voor het gedrukte origineel. Meet geen afstanden op de opnieuw gezette bladen.

Bij het vergelijken met de druk vallen enkele verschillen op die in deze editie behouden zijn.

- Blz. 34 en 39 dragen in de hoofdtekst de nummers § 1 en § 2. De gedrukte inhoudsopgave gebruikt § 2 en § 3. De lezer volgt voor de navigatie de inhoudsopgave.
- Blz. 43 verwijst bij het schoorsteenverband naar ‘fig. 41 en 72’. De bijbehorende reeks tekeningen op blz. 42 bevat fig. 71 en 72b.
- Blz. 52 vermeldt bij fig. 98 ‘Sch. 12 : 2.’ Deze ongewone schaal staat zo in de druk.
- Blz. 57 vermeldt bij fig. 120 ‘Detail G en H van fig. 23.’ De tekst op blz. 56 verwijst voor de reeks 117–120 naar fig. 53.

Na een bewerking moet elk figuurnummer aan het begin van een eigen bijschrift blijven staan, bijvoorbeeld `Fig. 53b. Matenplan. Sch. 1 : 80.` Bij het bouwen wordt de volgorde per bronblad gecontroleerd. In `tekeningen.json` geeft `rect` de linker- en bovenrand, breedte en hoogte in pixels van de dubbele scan. `clip` bevat punten binnen die rechthoek, `rotate` de draaiing in graden en `row` het nummer van de eerste figuur in een rij.

Kies **Afdrukken / PDF** en selecteer de PDF-printer van je browser. Gebruik het ingestelde papierformaat, schaal 100% en schakel de eigen kop- en voetteksten van de browser uit. Bij het volledige boek kunnen alle scans samen veel geheugen vragen.

## Hoofdstukken

| Blz. | Hoofdstuk |
| --- | --- |
| 1–33 | [De architectuur en de constructie](deel-01/01.md) |
| 34–82 | [Het matenplan en de steenverbanden](deel-01/02.md) |
| 83–102 | [Natuursteen voor gevels en gevelbekleeding](deel-01/03.md) |
| 103–122 | [Afdekking van muren](deel-01/04.md) |
| 123–161 | [Overspanning van muuropeningen](deel-01/05.md) |
| 162–210 | [Buitenmuren, binnenmuren en wanden](deel-01/06.md) |
| 211–263 | [Schoorsteenen en gebouwen](deel-01/07.md) |

## Onderhoud

De Markdownbestanden zijn de bron voor de tekst. Behoud de koppen per bladzijde en de eerste scanlink. Na handmatige wijzigingen bouwt `python3 Python/wattjes.py` de leesversie opnieuw op. De koppelingen met de scan werken voor regels die eenduidig in de transcriptie terug te vinden zijn. Gewijzigde regels kunnen die koppeling verliezen.

Voor een nieuwe OCR-proef zijn Python 3.10 of hoger, Pillow en Tesseract 5 met de Nederlandse taaldata nodig. Kies een nieuwe werkmap om eerder werk te behouden.

```sh
python3 Python/wattjes_ocr.py /tmp/wattjes-ocr
python3 Python/wattjes.py --proef /tmp/wattjes-ocr /tmp/wattjes-proeftekst
python3 Python/wattjes_ocr.py /tmp/wattjes-regels --format tsv
python3 -B Python/wattjes_regels.py /tmp/wattjes-regels
```

De laatste opdracht vernieuwt de regelposities in `deel-01/regels.js`. De oorspronkelijke scans en de gecorrigeerde hoofdstukken blijven bewaard.

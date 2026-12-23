# Boeken en platen

Start de lokale lezer vanuit de hoofdmap van Open Books met Python 3.11 of hoger.

```sh
python3 -B Python/wattjes_editor.py
```

Open [Boeken en platen](http://127.0.0.1:8765/collectie/), [Wattjes](http://127.0.0.1:8765/wattjes/reeks/) of het [tekeningenregister](http://127.0.0.1:8765/ifc-cad/). Voor de lokale lezer is de standaardbibliotheek van Python voldoende. Voor opdrachten aan Codex zijn ook een aangemelde Codex-CLI en verbinding nodig. Een opdracht gaat pas naar Codex als je de knop hiervoor gebruikt. Beoordeel het voorstel en sla de wijziging daarna op.

## Redactie en bron

Per uitgave zijn de [Markdown-teksten](tekst), [leesgegevens](data), [SVG-bladen](svg), [handmatige correcties](correcties) en [inhoudsopgaven](inhoud.json) apart te bewerken. De originele beelden zijn leidend voor paginalay-out, historische spelling en maatvoering. De automatische transcriptie kan fouten bevatten, met name bij oudere drukletters, formules, tabellen en figuurnummers. Bij Gugel bevat de tekst van het platenboek een beknopt register van de plaatkoppen. De belettering binnen de platen staat in de beelden en contouren.

De nummers identificeren de scans in leesvolgorde. Bij een dubbelblad verwijzen L en R naar de twee helften. Een enkel blad draagt de letter L. De bestandsnaam, het gedrukte paginanummer en het scannummer kunnen verschillen. Voor Gugel zijn de titelbladen, verschillende delen en beide opnamen van plaat I.3 behouden. Bij Vandepitte I is scan 579 het bestand `].jpg` uit de map van III. Het vervolgt de opsomming van `1_583.jpg` en eindigt met § 3.2.3.1, direct voor § 3.2.3.2 op `1_585.jpg`. De oorspronkelijke bestandsnamen en locaties blijven intact. Sprongen in bestandsnummers zijn niet aangevuld met zelfgemaakte pagina’s.

Wie Markdown buiten de lezer bewerkt, behoudt de bladkoppen en scanverwijzingen. Draai daarna `python3 -B Python/wattjes_reeks.py` om de wijzigingen naar de lezer over te nemen. In de lezer worden tekst en leesgegevens samen opgeslagen. Herladen is nodig als een andere redacteur dezelfde bladzijde heeft gewijzigd.

## Reproductie

De conversie gebruikt Python met OpenCV, NumPy, Pillow, orjson, PyMuPDF en tesserocr met Tesseract-taalbestanden nld en deu. Stel TESSDATA_PREFIX in op de map met de taalbestanden. Voor de afzonderlijke Wattjes-figuren is rsvg-convert nodig. De conversie gebruikt ook de bestaande OCR-gegevens in `output/wattjes/ocr` en de SVG’s van Wattjes. De door de lezer gebruikte IFCCAD-bestanden staan in [ifc-cad](../ifc-cad/README.md).

```sh
python3 -B Python/collectie_scan.py --jobs 8
python3 -B Python/collectie_uitgave.py
python3 -B Python/collectie_vignetten.py
python3 -B Python/collectie_cad.py --jobs 3
python3 -B Python/collectie_controle.py
python3 -B Python/collectie_register.py
python3 -B Python/collectie_proef.py
```

Tussenresultaten staan in `output/collectie`. De herkenning en de CAD-conversie slaan bestaande resultaten over. Voor een gewijzigde bron moet je de bijbehorende OCR- en CAD-cache vernieuwen. Bewaar handmatige CAD-bewerkingen in een aparte kopie. De controle van de teksteditor werkt met tijdelijke kopieën.

# Inleiding

Deze repository is onderdeel van OpenAEC. Deze repository bevat oude bouwkundige en architectonische boeken.

Het is begonnen uit frustratie omdat ik zelf jarenlang gezocht heb naar de boeken van [Prof. E.H. Gugel](https://nl.wikipedia.org/wiki/Eugen_Gugel) en van [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) via boekwinkeltjes.nl en dat deze nauwelijks tweedehands verkrijgbaar waren.

* Deze boeken zijn voor zover te achterhalen vrij van rechten. 
* Het zijn erg nuttige boeken die niet tot nauwelijks 2e hands te koop zijn.
* Daardoor is de kennis die hierin staat helaas niet meer te gebruiken door Ingenieurs, Architecten en Bouwmeesters. 

# Gebruik

Lees de [24 uitgaven in de bibliotheek](https://open-aec.com/academy/bibliotheek/). Je kunt zoeken in de tekst, de opmaak aanpassen en de bronbeelden naast de tekst openen. De digitale versies behouden de historische spelling. Controleer getallen, maten en formules altijd in de scan.

- [Wattjes, deel I, hoofdstuk 2](https://open-aec.com/academy/bibliotheek/lezen/?boek=wattjes-1&p=28&zijde=L) met 150 illustraties
- [Bronnen en redactie van de tien delen van Wattjes](wattjes/README.md)
- [Andere boeken en platen](collectie/README.md)
- [Tekeningenregister en CAD-lagen](ifc-cad/README.md)
- [Downloads van IFCCAD, SVG en de Wattjes-facsimiles](https://github.com/OpenAEC-Foundation/open-books/releases/tag/boeken-2026-12)

## Lokale bestanden

De scans en de bewerkbare Markdown-bestanden staan in deze repository. Download voor een uitgave het bijbehorende zipbestand van de release en pak dat uit in de hoofdmap van deze repository. De bronpaden blijven zo behouden. De afzonderlijke figuren van deel I en de samengestelde platen van deel X staan in twee aanvullende zipbestanden. Zet voor de lokale PDF-knop de bestanden `Wattjes-01.pdf` tot en met `Wattjes-10.pdf` in `output/pdf/wattjes/`. De PDF's zijn facsimiles met een eerdere zoeklaag. Voor recentere correcties gebruik je de leesuitgave.

De [controlelijst](ifc-cad/register.csv) bevat per bestand een SHA-256-controlesom. Met `python3 Python/collectie_bundels.py output/bundels` kun je de archieven opnieuw maken uit de lokale SVG- en IFCCAD-bestanden. De CAD-bestanden bevatten tweedimensionale contouren van de bronbeelden. Controleer de schaal voor gebruik.

# Rechten
* Het is soms erg lastig om te achterhalen of er auteursrechten op de boeken zitten.
* Mocht ik mij vergissen inzake de auteursrechten dan verzoek ik u contact op te nemen via maarten@3bm.co.nl. In dat geval zal ik de boeken per ommegaande verwijderen van dit project.

# Huidige collectie
* [Prof. E.H. Gugel](https://nl.wikipedia.org/wiki/Eugen_Gugel) Architectonische Vormenleer Platen
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 1 Muren en aangebouwde schoorsteenen
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 2 Vrijstaande schoorsteenen haarden en smitsen
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 3 Funderingen en Kelders Rioleeringen
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 4 Ramen Deuren Kozijnen
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 5 Binnen en buitenbetimmeringen leidingen
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 6 Vloeren, binten, kolommen, plafonds en skeletbouw
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 7 Gewelven van steen, hout, gewapend-beton en glas
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 8 Trappen van hout, ijzer, steen en gewapend beton roltrappen liften
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 9 Eenvoudige dakconstructies en dakbedekkingen
* [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes) Constructies van Gebouwen Deel 10 Moderne kapconstructies toren- en koepeldaken
* [Prof. D. Vandepitte](https://nl.wikipedia.org/wiki/Dani%C3%ABl_Vandepitte) Berekening van constructies Deel I
* [Prof. D. Vandepitte](https://nl.wikipedia.org/wiki/Dani%C3%ABl_Vandepitte) Berekening van constructies Deel II
* [Prof. D. Vandepitte](https://nl.wikipedia.org/wiki/Dani%C3%ABl_Vandepitte) Berekening van constructies Deel III
* (Deze is in het verleden gedownload van de website: www.berekeningvanconstructies.be die helaas niet meer bestaat)
* Ir A.P. Potma en Ir J.E. de Vries Staalconstructies, theorie, berekening en uitvoering
* [Arch. L. Zwiers](https://nl.wikipedia.org/wiki/Lambertus_Zwiers) Handboek Houtconstructies (via Arco van Wensen, Krijgsman Bouw)
* GBV 1950 Gewapend Beton Voorschriften
* Paneeldeuren, auteur onbekend.
* F.H. Mijling Moderne houten trappen deel 1
* [Entstehung, Folgen, Prüfung der statischen Berechnung](Entstehung%20Folgen%20Pruefung%20der%20statischen%20Berechnung) - Duitstalig hoofdstuk over statische berekeningen, 15 scans; auteur en publicatiejaar onbekend.

# Toekomstige collectie
* Overige boeken van [Prof. J.G. Wattjes](https://nl.wikipedia.org/wiki/J.G._Wattjes).
* Oudere betonnormen.
* Oude tijdschriften over de bouw.
* Boeken van reannissance architecten enz.

# Doelstellingen binnen OpenBooks
* Verbeteren en bijsnijden ingscande afbeeldingen tot een zodanige kwaliteit dat deze gebruikt kan worden voor reprints. 
* Integreren in aparte website.
* Tekst met OCR leesbaar en herkenbaar maken.
* Zorgen voor vindbaarheid in Google.
* Alle tekeningen digitaliseren in DXF/SVG

# Prof. E.H. Gugel Architectonische Vormenleer Platen
![Image](OpeningImage.JPG)

# Prof. J.G. Wattjes Constructies van Gebouwen Deel 1 Muren en aangebouwde schoorsteenen
![Image](OpeningImageWattjes1.JPG)

# Prof. J.G. Wattjes Constructies van Gebouwen Deel 2 Vrijstaande schoorsteenen haarden en smitsen
![Image](OpeningImage2.JPG)

# Prof. J.G. Wattjes Constructies van Gebouwen Deel 3 Funderingen en Kelders Rioleeringen
![Image](OpeningImageWattjes3.JPG)

# Prof. J.G. Wattjes Constructies van Gebouwen Deel 4 Ramen Deuren Kozijnen
![Image](OpeningImageWattjes4.jpg)

# Prof. J.G. Wattjes Constructies van Gebouwen Deel 5 Binnen en buitenbetimmeringen leidingen
![Image](OpeningImageWattjes5.jpg)

# Prof. J.G. Wattjes Constructies van Gebouwen Deel 7 Gewelven van steen, hout, gewapend-beton en glas
![Image](OpeningImageWattjes7.jpg)

# Constructies van Gebouwen Deel 8 Trappen van hout, ijzer, steen en gewapend beton roltrappen liften
![Image](OpeningImageWattjes8.jpg)

# Constructies van Gebouwen Deel 9 Eenvoudige dakconstructies en dakbedekkingen
![Image](OpeningImageWattjes9.jpg)

# Prof. D. VandePitte Berekening van constructies 
![Image](OpeningImagePitte.jpg)

* Ir A.P. Potma en Ir J.E. de Vries Staalconstructies, theorie, berekening en uitvoering
![Image](OpeningImagePotma.jpg)

# Arch. L. Zwiers Handboek Houtconstructies
![Image](OpeningImageZwiers.png)

# GBV1950
![Image](OpeningImage3.JPG)

# Paneeldeuren
![Image](OpeningImagePaneeldeur.png)

## OCR-correcties van 23 december 2026

Het [wijzigingenregister](correcties-leesuitgave.tsv) beschrijft 550 tekstwijzigingen op 461 leesbladen in de 24 uitgaven. De categorie `scan` omvat 43 gerichte ingrepen, waaronder het herstellen van het voorwoord van Wattjes II en titelpagina's. De categorie `woord` bevat 507 vervangingen van herkenningsfouten en aan elkaar geplakte woorden. Bij deze woordcorrecties is de context steekproefsgewijs bekeken. De overige inhoud van een aangepast blad kan nog fouten bevatten. Nummering in het register volgt de lokale bron-ID's. In de tekstkolommen staat `\n` voor een regeleinde.

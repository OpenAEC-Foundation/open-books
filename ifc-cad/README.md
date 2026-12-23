# Tekeningen van Open Books

Open het [tekeningenregister](http://127.0.0.1:8765/ifc-cad/) met de lokale boekserver. De [CSV](register.csv) koppelt elk nummer aan de oorspronkelijke bestandsnaam, de SVG en de IFCCAD-tekening. De laatste kolommen bevatten de SHA-256-controlesom en, waar beschikbaar, het nagekeken bijschrift.

## Van boek naar CAD

1. Kies een uitgave in het register. Zoek op scannummer, bestandsnaam of plaatkop. **In boek** brengt je bij de tekst en de oorspronkelijke scan.
2. Open **CAD-lagen**. Verplaats het blad met de muis en zoom met het wiel. Vink bijvoorbeeld *Tekstcontouren* en *Rand* uit. De kleuren helpen de lagen in de weergave te onderscheiden.
3. Met **Uitsnede** kies je twee tegenoverliggende hoeken van een detail. **Volledig blad** wist het kader.
4. Met **Kalibreer** klik je twee punten van een maatlijn aan. Vul de werkelijke afstand in millimeters in. Controleer een tweede bekende maat. Eén schaalfactor kan plaatselijke vervorming van papier of fotografie niet oplossen. Op een blad staan soms meerdere schalen.
5. Download **IFCCAD** of **DXF**. In de lagenweergave krijgt de kopie de gekozen lagen, uitsnede en schaal. De bronbestanden blijven behouden. De knoppen in het register downloaden het volledige blad zonder kalibratie.

## Bestanden en schaal

De inventaris volgt de aangeleverde scans, ook wanneer een foto twee bladzijden, verschillende details, een tabel of een omslag bevat. De mappen `wattjes-01-figuren` en `wattjes-10-platen` bevatten daarnaast de afzonderlijk uitgewerkte figuren en samengestelde uitvouwplaten.

De bestanden gebruiken het IFCCAD-profiel 0.15.0 met gesloten 2D-polylijnen. Elk object heeft eigen hoekpunten en een laagverwijzing. Het model heeft een Y-as naar boven, een oorsprong linksonder en een werkmaat van 0,1 mm per pixel van het georiënteerde bronbeeld. Voor uitsneden komt de oorsprong linksonder in het kader. De DXF-export gebruikt LWPOLYLINE en millimeters.

| Laag | Betekenis |
| --- | --- |
| TEKENING | Grotere contouren |
| DETAIL | Fijne contouren, arcering en kleine symbolen |
| TEKSTCONTOUR | Contouren bij herkende woorden |
| RAND | Contouren dicht bij de bladrand |

De laagindeling is automatisch. Bij het uitschakelen van tekst kunnen ook kleine tekens of maatcijfers verdwijnen. Controleer de scan en alle lagen. De geometrie volgt de randen van de drukinkt. Ook foto’s, vlekken en letters kunnen lijnwerk opleveren. Assen, boogstralen, bouwelementen en maatrestricties zijn niet gereconstrueerd. De leesomgeving bevat de bewerkbare boektekst.

## Controle

`Python/collectie_controle.py` vergelijkt de bronverwijzing, coördinaten, objectnummers, modelverwijzingen, laagverdeling, aantallen hoekpunten en SVG-afmetingen. De SHA-256 in het register hoort bij de gecontroleerde versie. De zelfstandige lezer in `Python/boeken-cad` gebruikt de officiële Rust-bibliotheek uit de naastliggende repository `ifccad`. Getest met revisie `1124e6561df2e009a5534b88179df75d51fb00c9`.

Vanuit de hoofdmap van Open Books kun je een steekproef openen met

```sh
cargo run --release --locked --manifest-path Python/boeken-cad/Cargo.toml -- ifc-cad/paneeldeuren/001.ifccad
```

Als een oudere CAD-editor het profiel niet inleest, gebruik de DXF-download via de lokale boekserver.

Het [controleverslag](controle.md) geeft de uitkomst per map. Met de bestaande conversiecache kun je het verslag opnieuw samenstellen. Geef het pad van de gecompileerde lezer als argument mee, bijvoorbeeld

```sh
python3 -B Python/collectie_rapport.py Python/boeken-cad/target/release/boeken-cad
```

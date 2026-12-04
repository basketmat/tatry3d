# tatry3d

Mapa 3D Tatr z dolinami opracowanymi w szczegółach.

- `index.html`: przegląd całych Tatr (Copernicus DEM GLO-30, przewyższenie ×1,4) z kropkami dolin; lista dolin w `tatry/valleys.json`.
- `zelene-pleso/`: Dolina Zeleného plesa z lidaru 1 m: drogi wspinaczkowe, podejścia od Chaty pri Zelenom plese, warstwa zimowa (nachylenie stoków, ekspozycja lawinowa podejść). Dodaj `?zima` do adresu, żeby otworzyć od razu zimę.

Strona statyczna (Three.js z jsDelivr).

## Dane
- Przegląd Tatr: Copernicus DEM GLO-30 © DLR e.V. 2010–2014 i © Airbus Defence and Space GmbH 2014–2018, udostępnione w ramach programu Copernicus przez UE i ESA
- Lidar DMR 5.0 i ortofotomapa: © ÚGKK SR, CC BY 4.0 (wysokości obniżone o 42,4 m z elipsoidalnych do n.p.m.)
- Szlaki, szczyty, stawy: © OpenStreetMap contributors, ODbL
- Drogi: opisy z tatry.nfo.sk, drytooling.pl, miropeto.sk i innych źródeł podanych przy każdej drodze; linie są schematyczne

## Budowanie
Skrypty w `build/` (Python: numpy, scipy, pillow, pyproj). Surowe dane (DEM 1 m, kafle ortofoto, eksport Overpass) nie są w repozytorium.

Linie dróg i ekspozycja lawinowa to pomoc w orientacji, nie topo ani ocena zagrożenia.

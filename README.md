# tatry3d · Dolina Zeleného plesa

Model 3D doliny Zielonego Stawu Kieżmarskiego (Tatry Wysokie) z lidaru 1 m, z drogami wspinaczkowymi, podejściami od Chaty pri Zelenom plese i warstwą zimową (nachylenie stoków, ekspozycja lawinowa podejść).

Strona statyczna: `index.html` + `app.js` (Three.js z jsDelivr). Dodaj `?zima` do adresu, żeby otworzyć od razu warstwę zimową.

## Dane
- Lidar DMR 5.0 i ortofotomapa: © ÚGKK SR, CC BY 4.0 (wysokości obniżone o 42,4 m z elipsoidalnych do n.p.m.)
- Szlaki, szczyty, stawy: © OpenStreetMap contributors, ODbL
- Drogi: opisy z tatry.nfo.sk, drytooling.pl, miropeto.sk i innych źródeł podanych przy każdej drodze; linie są schematyczne

## Budowanie
Skrypty w `build/` (Python: numpy, scipy, pillow, pyproj). Surowe dane (DEM 1 m, kafle ortofoto, eksport Overpass) nie są w repozytorium.

Linie dróg i ekspozycja lawinowa to pomoc w orientacji, nie topo ani ocena zagrożenia.

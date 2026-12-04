# Sistem hibrid de recomandare de filme cu Recombee și LLM

## 1. Sursa datelor

Proiectul utilizează datasetul MovieLens 32M, care conține:

- 87.585 de filme;
- 32.000.204 ratinguri;
- 2.000.072 de înregistrări de tip tag.

Fișierele principale utilizate sunt `movies.csv`, `ratings.csv` și `tags.csv`.

## 2. Analiza exploratorie a datelor

Analiza inițială a evidențiat o distribuție dezechilibrată a popularității filmelor:

- 63,51% dintre filme au mai puțin de 10 ratinguri, inclusiv filmele fără evaluări;
- mediana numărului de ratinguri per film este 5;
- 3.153 de filme nu au ratinguri;
- 36.262 de filme nu au tag-uri.

Aceste caracteristici justifică necesitatea unei selecții controlate a subsetului de lucru.

## 3. Strategia de selecție a subsetului

Pentru reducerea complexității computaționale și facilitarea integrării cu Recombee, a fost selectat un subset de 5.000 de filme.

Metoda utilizată este eșantionarea aleatorie stratificată proporțională (Proportional Stratified Random Sampling), pe baza a două dimensiuni:

- ratingul mediu al filmului;
- popularitatea, exprimată prin numărul de ratinguri primite.

A fost impus un prag minim de 10 ratinguri per film, rezultând o populație eligibilă de 31.961 de filme.

Pragul reprezintă un compromis între diversitatea catalogului și disponibilitatea interacțiunilor necesare filtrării colaborative.

Selecția utilizează un seed fix (`random_state=42`), iar identificatorii filmelor sunt salvați pentru asigurarea reproductibilității experimentelor.

## 4. Validarea subsetului

Subsetul rezultat conține:

- 5.000 de filme;
- 5.143.803 ratinguri;
- 304.605 înregistrări de tip tag;
- 4.443 de filme cu tag-uri;
- 557 de filme fără tag-uri.

| Categoria ratingului mediu | Filme eligibile (%) | Subset (%) |
|---|---:|---:|
| Foarte slab cotate | 0,38 | 0,38 |
| Slab cotate | 10,07 | 10,04 |
| Mediu cotate | 63,08 | 63,10 |
| Bine cotate | 26,47 | 26,48 |
| Foarte bine cotate | 0,00 | 0,00 |

Diferența maximă observată între distribuțiile ratingurilor medii, la precizia de raportare utilizată, este de 0,03 puncte procentuale.

Distribuția popularității este, de asemenea, păstrată cu diferențe minime.

## 5. Limitări și bias de selecție

Subsetul nu este complet lipsit de bias, deoarece pragul de minimum 10 ratinguri exclude filmele foarte puțin evaluate.

Această alegere este justificabilă pentru componenta collaborative filtering, iar selecția stratificată păstrează distribuțiile populației eligibile.

Absența filmelor cu rating mediu peste 4,5 este o consecință a pragului minim de evaluări, nu a excluderii deliberate a filmelor foarte bine cotate.

Reprezentativitatea în raport cu genurile, anii de lansare și activitatea utilizatorilor necesită validare suplimentară.

## 6. Îmbogățirea semantică utilizând LLM-uri

Metadatele originale sunt limitate la titlu, genuri, an și tag-uri furnizate de utilizatori.

În subsetul selectat, 11,14% dintre filme nu dispun de tag-uri. Această limitare motivează utilizarea modelelor lingvistice pentru extinderea caracteristicilor descriptive.

Atributele semantice propuse sunt:

- themes;
- tone;
- style;
- pace;
- setting;
- audience;
- keywords.

Atributele vor fi generate offline, salvate într-un format structurat și reutilizate fără apeluri repetate către API.

Se va urmări reducerea riscului de generare a informațiilor incorecte, în special pentru filmele obscure sau cu metadate insuficiente.

## 7. Obiectiv experimental

Se urmărește evaluarea impactului îmbogățirii semantice asupra performanței sistemului hibrid de recomandare.

Vor fi comparate configurații cu și fără atribute generate de LLM, utilizând același subset, aceleași interacțiuni de antrenare și aceleași condiții de evaluare.

Metricile propuse sunt Precision@K și Recall@K.

Îmbunătățirea performanței reprezintă o ipoteză care trebuie validată experimental, nu un rezultat deja demonstrat pentru sistemul Recombee.

## 8. Proveniența codului

Proiectul reutilizează selectiv componente de preprocesare, îmbogățire semantică și evaluare dezvoltate anterior în cadrul unei cercetări individuale de disertație.

Proiectul comun este dezvoltat separat, cu propriul subset, propriile integrări și propriile rezultate experimentale.

9. Alegerea modelului lingvistic

Pentru etapa de îmbogățire semantică a fost selectat modelul Gemini 2.5 Flash.

Alegerea se bazează pe următoarele considerente:

Rezultatele similare obținute în experimentele preliminare realizate anterior cu GPT, Gemini și Claude.

Costul estimativ redus al procesării unui catalog de 5.000 de filme.

Suportul pentru generarea răspunsurilor JSON conform unei scheme predefinite.

Posibilitatea reutilizării și adaptării unei implementări existente.

Experimentele anterioare au utilizat atribute semantice generate pentru numai 100 de filme, ceea ce limitează generalizarea rezultatelor privind performanța relativă a modelelor.

Alegerea Gemini reprezintă, prin urmare, o decizie pragmatică, nu o demonstrație a superiorității sale.

Obiectivul proiectului nu este compararea mai multor modele lingvistice, ci măsurarea impactului îmbogățirii semantice asupra performanței sistemului hibrid de recomandare bazat pe Recombee.

Atributele semantice vor fi generate o singură dată pentru catalogul selectat și salvate local, reducând costurile și asigurând consistența experimentelor ulterioare.

## 10. Validarea suplimentară a subsetului

Pentru verificarea reprezentativității subsetului au fost analizate distribuțiile genurilor, disponibilitatea metadatelor și activitatea utilizatorilor.

Deși genurile nu au constituit un criteriu explicit de stratificare, distribuția acestora a fost păstrată cu o diferență maximă de aproximativ 0,58 puncte procentuale față de populația eligibilă.

Subsetul conține 200.496 de utilizatori unici și 5.143.803 ratinguri. Numărul mediu de filme evaluate per utilizator este de aproximativ 25,66, iar mediana este de 12.

Dintre utilizatori, 85,35% au evaluat cel puțin 5 filme, iar 59,22% au evaluat cel puțin 10 filme.

Aceste rezultate susțin utilizarea subsetului pentru experimente de filtrare colaborativă, fără a garanta însă performanța algoritmului.

Analiza disponibilității metadatelor a identificat:

- 24 de filme fără an de lansare identificat;
- 110 filme fără genuri specificate;
- 557 de filme fără tag-uri.

Aceste filme sunt păstrate în catalog, deoarece metadatele incomplete reprezintă o situație relevantă pentru investigarea contribuției îmbogățirii semantice prin LLM.

Volumul interacțiunilor care vor fi importate în Recombee va fi stabilit în funcție de constrângerile tehnice și comerciale ale platformei.

Graficele rezultate în urma analizei sunt salvate în directorul `reports/figures`.
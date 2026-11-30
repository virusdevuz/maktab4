# Manba xaritasi

Asosiy matn: `doc_b` (`Mening maktabim  to'liq  varianti.docx`), 2 831 paragraf.
Paragraf raqamlari `reports/_raw/doc_b_text.txt` dagi `NNNN :` prefikslari.

| Mavzu | Paragraf | Model / sahifa |
|---|---:|---|
| Kitobning maqsadi, 70 yillik yubiley | 0003, 0005 | `HistoricalEvent` (2024), `ArchiveDocument` (book), `SchoolFact` (anniversary) |
| Maktabning ochilishi, rus/o'zbek sinflari | 0023–0026 | `SchoolProfile`, `HistoricalPeriod` (p1), `HistoricalEvent` (1954) |
| Alisher Navoiy nomi | 0024–0025 | `SchoolProfile.historical_name`, `DataConflict` (school-name) |
| Direktorlar | 0127–0192 | `LeadershipProfile` |
| Aminov A. I. | 0127–0128 | `LeadershipProfile` (aminov) |
| Aminova M. M. | 0130–0131 | `LeadershipProfile` (aminova), `HistoricalEvent` (1965) |
| Zaripova G. G. | 0133–0134 | `LeadershipProfile` (zaripova) |
| Oqilova M. O. | 0141–0142 | `LeadershipProfile` (oqilova), `HistoricalEvent` (1985) |
| Ibragimov S. A. | 0173–0174 | `LeadershipProfile` (ibragimov), `HistoricalEvent` (1987) |
| Fayzullaeva M. I. | 0178–0180 | `LeadershipProfile` (fayzullaeva), `HistoricalEvent` (1997) |
| Nizomova M. B. | 0184–0187 | `LeadershipProfile` (nizomova), `HistoricalEvent` (2002) |
| Radjabova Z. I. | 0190–0192 | `LeadershipProfile` (radjabova), `HistoricalEvent` (2004) |
| Nemis tili o'qitilishi | 0492–0495 | `EducationalDirection` (german), `HistoricalEvent` (1963), `TeacherProfile` (shtelli) |
| KID do'stlik klubi | 0495 | `TeacherProfile` (shtelli), `HistoricalPeriod` (p2) |
| 1976-yil zilzilasi | 2320 | `HistoricalEvent` (1976), `HistoricalPeriod` (p3) |
| 1978-yil yangi bino | 0532 | `HistoricalEvent` (1978), `HistoricalPeriod` (p3) |
| Mustaqillik davri | 0658–0661 | `HistoricalPeriod` (p4), `HistoricalEvent` (1991) |
| Yurgen Rayss | 0660–0661, 1888 | `HistoricalEvent` (1994), `Partnership` (embassy) |
| Bonn — birodar shaharlar | 1541 | `Partnership` (bonn_city), `HistoricalEvent` (2000) |
| Beethoven-Gymnasium | 1560, 1566 | `Partnership` (beethoven), `InternationalProject` (beethoven) |
| SPICE ekologiya loyihasi | 1571–1789 | `Partnership` (emilie), `InternationalProject` (spice), `Achievement` (spice-21) |
| EXPO-2010 Shanxay | 1772 | `InternationalProject` (expo), `Achievement` (expo-2010) |
| PASCH loyihasi | 1791–1871 | `Partnership` (pasch, goethe), `InternationalProject` (pasch) |
| Goethe sertifikatlari 150+ | 1871 | `Achievement` (goethe-150), `SchoolFact` (goethe) |
| Inda-Gymnasium, Axen | 1921–2079 | `Partnership` (inda), `InternationalProject` (inda) |
| 2023-yil oktyabr tashrifi | 1991 | `HistoricalEvent` (axen-visit), `Event` (inda-2023) |
| 2024-yil aprel safari | 2046 | `HistoricalEvent` (axen-trip), `Event` (axen-2024) |
| Fridrix Shiller nomi | 2113 | `SchoolProfile.commemorative_name`, `HistoricalEvent` (schiller) |
| «21-asr maktabi» | 1770 | `Achievement` (spice-21), `HistoricalEvent` (21school) |
| «Eng zamonaviy maktab» | 2115 | `Achievement` (modern-school), `HistoricalEvent` (modern) |
| O'quvchilar sertifikatlari 2024–2025 | 1531 | `SchoolFact` (certificates), `Achievement` (certificates-2025) |
| Bitiruvchilar taxminiy soni | 2705 | `SchoolFact` (graduates) |
| Kutubxona fondi | 1106 | `SchoolFact` (library), `ArchiveDocument` (library) |
| Ustozlar xotiralari | 0044–0089, 2290–2347 | `TeacherProfile`, `ArchiveDocument` (memories) |
| Xatamova O. S. | 0032–0033, 2781 | `LeadershipProfile` (xatamova), `TeacherProfile` (xatamova) |
| Attestatsiya Excel | — | `SourceDocument` (attestation_xlsx), `ImportedRecord` (excluded) |

## Tasvir manbalari

`reports/image_mapping.json` har bir tasvir uchun `id`, `sha256`, `width`,
`height`, `paragraph`, `rId` va `caption_candidate` beradi. Ommaviy
`MediaAsset` yozuvlari shu mappingdagi 15 ta shaxssiz tasvirga bog'langan.
777 ta tasvir alohida tekshirilgan; ularning nomzod yozuvlari o'chirilgan,
asl fayllar `private_sources/extracted/images/` da saqlanadi.

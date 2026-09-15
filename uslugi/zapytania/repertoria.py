"""Repertoria sygnatur orzeczeń — wykaz dla `rozbior.py`. PLIK GENEROWANY.

Źródło: `orzecznictwo.orzeczenie.sygnatura_norm`, 15.09.2026; skrypt
`uslugi/zapytania/buduj_repertoria.py` (tam progi i wyjątki). Kolejność: od
najczęstszego. Człon pisany jak w `sygnatura_norm` — wersaliki bez polskich
znaków, ukośnik bez spacji, drugi człon po spacji („A CA", „SO LD").
"""

# Z wydziałem rzymskim: „III CZP 34/20", „II SA/WA 291/10", „XI 1CA 527/13".
Z_WYDZIALEM = frozenset({
    "SA/WA", "C", "SA/GL", "CA", "SA/PO", "SA/KR", "SA/WR", "SA/LD", "ACA", "OSK", "U",
    "SA/GD", "FSK", "KA", "SA/LU", "GSK", "K", "CSK", "SA/SZ", "SA/BD", "AUA", "SA/RZ",
    "SA/BK", "SA/GO", "SA/OL", "OZ", "KK", "SA/KE", "SAB/WA", "AKA", "GC", "CZ",
    "SA/OP", "SA", "GZ", "FZ", "GA", "PA", "P", "CO", "UK", "NS", "RC", "W", "KO",
    "ACZ", "PK", "SAB/WR", "SAB/KR", "USK", "UA", "CSKP", "AGA", "SAB/LU", "SO/WA",
    "OW", "KZ", "SA/KA", "SAB/GL", "SAB/PO", "CNP", "AME", "SAB/GD", "SAB/LD", "NSW",
    "KOW", "PSK", "SAB/SZ", "AUZ", "NSP", "S", "CZP", "PZ", "UZ", "SAB/BD", "SAB/BK",
    "SAB/OL", "USKP", "SAB/GO", "NSWR", "OPP", "AMC", "SAB/RZ", "KS", "APA", "PKN",
    "AKZ", "CK", "AMA", "SO/KR", "SAB/OP", "KB", "NSNC", "SAB/KE", "NWW", "RN", "UKN",
    "SO/WR", "PSKP", "ZO", "SO/GL", "KP", "AMT", "SO/LU", "AKZW", "SAB", "SO/GD", "NO",
    "ZS", "RCA", "CKN", "GW", "NSM", "KZP", "SO/OP", "ARN", "SK", "NSK", "SO/BD",
    "GCO", "NKRS", "SO/OL", "SW", "CB", "NC", "SO/LD", "PUO", "CGG", "SO/BK", "SO/PO",
    "KKN", "ZK", "PZP", "SPP", "DO", "SO/SZ", "ZB", "PO", "KOP", "KRS", "UZP", "GNC",
    "ACO", "SO/GO", "AMW", "ZI", "GPP", "SO/RZ", "SO/KE", "BP", "DSI", "SPP/GO",
    "SO LD", "FPP", "FPS", "ONP", "PRN", "AMK", "KZW", "NZ", "ZOW", "AKO", "GWO",
    "AZP", "OPS", "FNP", "ZP", "UO", "BU", "APZ", "DK", "AMZ", "URN", "RNS", "NSKP",
    "GUP", "NB", "FW", "AGZ", "DSK", "ZIZ", "ZSK", "SPP/PO", "GZD", "PUB", "ZW",
    "NSNK", "DIZ", "SO", "DI", "CNPP", "APO", "GWZT", "SPP/WA", "GNP", "PUNP", "AGO",
    "GRK", "SZ", "CS", "A CA", "GPS", "GUU", "SAB/KA", "AKP", "DOW", "DSS", "KKO",
    "ZPI", "NSZ", "SZP", "ZZ", "CBO", "NSPO", "NZP", "ZPU", "GU", "GNS", "SPP/OL",
    "NP", "ZSG", "SPP/GD", "AO", "KO-O", "CSP", "NKD", "UR", "OKW", "PUNPP", "RCO",
    "CG-G", "SPP/BK", "CKU", "DS", "AMO", "DPI", "DSP", "GWZ", "A UA", "DIO", "GWWP",
    "SPP/SZ", "SPZP", "A CZ", "PR", "CR", "NE", "SPP/WR", "CN", "DSG", "GRS", "GRZ",
    "KSP", "CRN", "KO/WA", "NOZP", "R C", "SA/GI", "ZZP", "BPZ", "DZP", "GRP", "GUO",
    "KBO", "NC-E", "R CA", "S U", "SA/OI", "SPP/BD", "A UZ", "AS", "BO", "FS", "GOK",
    "GRU", "NS REJ PR", "NSNP", "NSNU", "NSNZP", "P-PM", "PEN", "RCZ", "SPP/KR",
})

# Bez wydziału: „K 43/05", „FSK 1952/04", „KIO 12/20", „SA/RZ 12/04".
BEZ_WYDZIALU = frozenset({
    "KIO", "TS", "KIO/UZP", "SA/RZ", "SA/SZ", "FSK", "OSK", "GSK", "SK", "SNO",
    "SA/WR", "K", "SA/BK", "P", "TW", "SA/GD", "SA/BD", "SA/PO", "SA/KR", "SA/KA",
    "SDI", "SA/LU", "IC", "U", "SA/L", "GZ", "WZ", "WA", "OZ", "FZ", "OPK", "OPS",
    "WO", "FPS", "W", "KIO/W", "IIK", "WK", "KSP", "S", "OW", "FPK", "T", "DZ KW",
    "SAB/SZ", "KIO/KD", "WSP", "IA CA", "IXU", "KP", "VIIIK", "SAB/RZ", "IVP",
    "KIO/UZO", "OSA", "IIKA", "SAB/BK", "WD", "SAB/BD", "WKN", "KIO/KU", "WZP", "FSA",
    "SAB/WR", "UW", "PP", "KPT",
})

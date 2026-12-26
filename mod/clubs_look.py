"""How each club looks: title, label, badge drawing and kits. Slot order is the game's own team order."""
W, K, R, G, B, Y = "FFFFFF", "101010", "D01828", "108040", "1838B0", "F8D010"
N, DG, SK, GY, OR, GR = "182858", "0A5030", "70BCF0", "909090", "F07020", "801828"
# slot: (title, label, new badge or None, home, away, keeper);  kit = [shirt, shorts, socks, number, stripe]
# new badge = (outline, letters, fill style, [background, main, second, letter colour])
CLUBS = {
0: ("CRUZEIRO", "CRUZEIRO", None, [B, W, W, "white"], [W, B, W, "blue"], "30B060"),
1: ("PALMEIRAS", "PALMEIRA", None, [DG, W, DG, "white"], [W, DG, W, "green"], "F0A030"),
2: ("BOTAFOGO", "BOTAFOGO", None, [W, K, GY, "red", K], [K, K, K, "white"], "E0C020"),
3: ("CORITIBA", "CORITIBA", ("round", "CFC", "ring", [W, DG, W, DG]), [W, K, W, "green"], [DG, W, DG, "white"], "E8C020"),
4: ("BRAGANTINO", "BRAGANT.", None, [W, R, W, "red"], [N, N, N, "white"], "38C048"),
5: ("PONTE PRETA", "P. PRETA", ("shield", "", "sash", [W, K, W, K]), [W, K, W, "red", W], [K, K, K, "white"], "F0D020"),
6: ("GREMIO", "GREMIO", None, [SK, K, W, "white", K], [W, W, W, "blue"], "F0D020"),
7: ("JUVENTUDE", "JUVENTUD", None, [G, W, G, "white", W], [W, W, W, "green"], "3060C8"),
8: ("FLAMENGO", "FLAMENGO", None, [R, W, R, "white", K], [W, K, W, "red"], "30B0B0"),
9: ("REMO", "REMO", ("shield", "CR", "plain", [W, N, N, W]), [N, W, N, "white"], [W, N, W, "blue"], "38C048"),
10: ("CORINTHIANS", "CORINTH.", None, [W, K, W, "black"], [K, K, K, "white"], "F0D020"),
11: ("VITORIA", "VITORIA", None, [R, K, R, "white", K], [W, W, W, "red"], "38C048"),
12: ("FLUMINENSE", "FLUMINEN", None, [GR, W, W, "white", DG], [W, GR, W, "crimson"], "A0A0A8"),
13: ("INTER", "INTER", None, [R, W, W, "white"], [W, R, W, "red"], "303848"),
14: ("SANTOS", "SANTOS", None, [W, W, W, "black"], [K, K, W, "white", W], "40C0D0"),
15: ("SAO PAULO", "SAOPAULO", None, [W, W, W, "red"], [R, K, R, "white", K], "F0D020"),
16: ("ATHLETICO", "ATHL. PR", ("round", "", "stripes", [W, R, K, R]), [R, K, K, "white", K], [W, W, W, "red"], "38C048"),
17: ("GOIAS", "GOIAS", None, [G, W, G, "white"], [W, G, W, "green"], "F0A030"),
18: ("CRICIUMA", "CRICIUMA", None, [Y, K, Y, "black", K], [W, W, W, "black"], "3060C8"),
19: ("BAHIA", "BAHIA", None, [W, B, R, "blue"], [B, B, B, "white", R], "38C048"),
20: ("SPORT", "SPORT", None, [R, K, K, "gold", K], [Y, K, Y, "red"], "A0A0A8"),
21: ("VASCO", "VASCO", None, [K, K, K, "white"], [W, W, W, "black"], "F0D020"),
22: ("ATLETICO MG", "ATLET.MG", None, [K, K, W, "red", W], [W, W, W, "black"], "38C048"),
23: ("MIRASSOL", "MIRASSOL", ("shield", "M", "plain", [W, Y, Y, G]), [Y, G, Y, "green"], [W, W, W, "green"], "3060C8"),
24: ("CHAPECO", "CHAPECO", ("round", "ACF", "ring", [W, G, W, G]), [G, G, G, "white"], [W, W, W, "green"], "F07828"),
25: ("CEARA", "CEARA", ("shield", "CSC", "bars", [W, K, W, R]), [K, K, W, "red", W], [W, W, W, "black"], "F0D020"),
26: ("FORTALEZA", "FORTALEZ", ("shield", "FEC", "band", [W, B, R, W]), [B, B, B, "white", R], [W, W, W, "blue"], "38C048"),
27: ("VILA NOVA", "VILANOVA", ("shield", "VN", "plain", [W, R, R, W]), [R, R, R, "white"], [W, W, W, "red"], "303848"),
28: ("NOVORIZONT", "NOVORIZ.", ("shield", "GN", "top", [W, Y, K, K]), [Y, K, Y, "black"], [K, K, K, "gold"], "38C048"),
29: ("ATLETICO GO", "ATLET.GO", ("shield", "ACG", "bars", [W, R, K, W]), [R, K, R, "white", K], [W, W, W, "red"], "38C048"),
30: ("CRB", "CRB", ("round", "CRB", "ring", [W, R, W, R]), [R, W, R, "white"], [W, R, W, "red"], "F0D020"),
31: ("S.BERNARDO", "S.BERNAR", ("shield", "SB", "top", [W, Y, K, K]), [Y, K, K, "black"], [W, K, W, "black"], "3060C8"),
32: ("OPERARIO", "OPERARIO", ("round", "OF", "ring", [W, K, W, K]), [K, W, K, "white", W], [W, K, W, "black"], "F0D020"),
33: ("BOTAFOGO SP", "BOTAF.SP", ("shield", "BFC", "top", [W, R, K, W]), [R, W, K, "white"], [W, R, W, "red"], "38C048"),
34: ("ATHLETIC", "ATHL.CLB", ("shield", "AC", "half", [W, K, W, R]), [K, K, K, "white", W], [W, W, W, "black"], "F07828"),
35: ("CUIABA", "CUIABA", ("shield", "CEC", "top", [W, G, Y, Y]), [Y, G, Y, "green"], [G, G, G, "gold"], "A0A0A8"),
36: ("NAUTICO", "NAUTICO", ("shield", "CNC", "bars", [W, R, W, K]), [R, W, R, "black", W], [W, W, W, "red"], "3060C8"),
37: ("AVAI", "AVAI", ("shield", "AFC", "top", [W, B, SK, W]), [B, B, B, "white", W], [W, B, W, "blue"], "F0D020"),
38: ("LONDRINA", "LONDRINA", ("round", "LEC", "ring", [W, SK, W, B]), [SK, W, SK, "blue", W], [W, W, W, "blue"], "F0D020"),
39: ("AMERICA MG", "AMER. MG", ("round", "AFC", "ring", [W, DG, K, W]), [G, K, G, "white", K], [W, W, W, "green"], "F0A030"),
40: ("SERIE A", "SERIE A", ("cup", "A", "plain", [W, Y, "C08010", K]), [Y, B, W, "green"], [B, W, B, "white"], "38C048"),
41: ("SERIE B", "SERIE B", ("cup", "B", "plain", [W, "B8C0C8", "707880", K]), [W, B, W, "blue"], [K, K, K, "white"], "F07828")}
# one trim colour in the team photo (collar, band or chest number), by slot
TRIM = dict(zip(range(42), "white white black green red black black white black white black black green white black red black white black red black white black green white black red white black black white black black black black green red white white black blue blue".split()))
# main shirt colour: when two clubs share a group, the visiting side wears its away kit
GROUPS = {"blue": (0, 9, 26, 37), "green": (1, 7, 17, 24, 39), "white": (2, 3, 4, 5, 10, 14, 15, 19, 41), "red": (8, 11, 12, 13, 16, 20, 27, 29, 30, 33, 36),
          "black": (21, 22, 25, 32, 34), "yellow": (18, 23, 28, 31, 35, 40), "sky": (6, 38)}

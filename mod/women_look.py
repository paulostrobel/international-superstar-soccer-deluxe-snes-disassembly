"""Order and looks of the women's teams. All but two clubs share title, badge and kits with the men's club."""
from clubs_look import W, K, GR
TITLE = ("FUTEBOL", "FEMININO")
# (club in women.csv, slot of the men's club whose looks it takes)
ORDER = [("Sao Paulo", 15), ("Corinthians", 10), ("Palmeiras", 1), ("Ferroviaria", 12), ("Flamengo", 8), ("Bahia", 19),
         ("Cruzeiro", 0), ("Gremio", 6), ("Internacional", 13), ("Bragantino", 4), ("Fluminense", 12), ("Santos", 14),
         ("Atletico-MG", 22), ("Mixto", 22), ("Juventude", 7), ("America-MG", 39), ("Vitoria", 11), ("Botafogo", 2)]
BADGES = {"Ferroviaria": ("FERROVIARIA", "FERROVIA", ("shield", "AFE", "plain", [W, GR, GR, W])),
          "Mixto": ("MIXTO", "MIXTO", ("round", "MEC", "ring", [W, K, W, K]))}
KITS = {"Ferroviaria": ([GR, W, GR], 3, "white")}      # home shirt, shorts, socks; clash group (order of GROUPS); number colour

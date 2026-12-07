"""Abrir a base e registar recolhas."""
import datetime as dt
import os
import sqlite3

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
BASE = os.path.join(RAIZ, "dados", "atlas.db")


def abrir(caminho=BASE):
    con = sqlite3.connect(caminho)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    with open(os.path.join(AQUI, "esquema.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    return con


def agora():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def nova_recolha(con, tipo, fonte, notas=""):
    cur = con.execute(
        "INSERT INTO recolhas (quando, tipo, fonte, registos, erros, notas) VALUES (?,?,?,0,0,?)",
        (agora(), tipo, fonte, notas))
    return cur.lastrowid


def fechar_recolha(con, rid, registos, erros, notas=None):
    con.execute("UPDATE recolhas SET registos=?, erros=?, notas=COALESCE(?, notas) WHERE id=?",
                (registos, erros, notas, rid))
    con.commit()


def destinos(con):
    return con.execute("SELECT * FROM destinos ORDER BY codigo").fetchall()

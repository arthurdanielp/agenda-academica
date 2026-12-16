"""Desenha somente snapshots retornados pelo gerenciador."""
from __future__ import annotations
import tkinter as tk
from collections import deque
from . import tema as t


def _caixa(c, x, y, w, h, linhas, preenchimento=t.PRIMARIA_CLARA, contorno="#A5B4FC", tag=None):
    tags = (tag,) if tag else ()
    c.create_rectangle(x-w/2, y-h/2, x+w/2, y+h/2, fill=preenchimento, outline=contorno, width=1, tags=tags)
    c.create_text(x, y, text="\n".join(linhas), fill=t.TEXTO, justify="center",
                  font=(t.FONTE, 9, "bold"), width=w-10, tags=tags)


def desenhar_arvore(diagrama, arvore, selecionar=None, *, binaria=True):
    diagrama.limpar()
    if arvore.raiz is None:
        diagrama.mensagem("Sem nós: cadastre atividades para visualizar a estrutura.")
        return
    c = diagrama.canvas
    nos = {no.id: no for no in arvore.nos}
    pos = {}
    ordem = []
    # Reserva colunas para folhas; usa percurso iterativo para títulos longos.
    pilha = [(arvore.raiz, 0, False)]
    cursor = 0
    while pilha:
        ident, profundidade, processado = pilha.pop()
        no = nos[ident]
        filhos = [x for x in no.filhos if x is not None]
        if not processado:
            pilha.append((ident, profundidade, True))
            for filho in reversed(filhos):
                pilha.append((filho, profundidade+1, False))
            continue
        if filhos:
            xs = [pos[f][0] for f in filhos]
            x = (xs[0] + xs[-1]) / 2
        else:
            x = 80 + cursor * 145
            cursor += 1
        pos[ident] = (x, 55 + profundidade * 100)
        ordem.append(ident)

    canvas_w = max(450, c.winfo_width())
    largura = 160+(cursor-1)*145
    offset = max(0, (canvas_w-largura)/2)
    pos = {i: (x+offset,y) for i,(x,y) in pos.items()}
    for no in arvore.nos:
        x,y = pos[no.id]
        for idx, filho in enumerate(no.filhos):
            if filho is None:
                continue
            fx,fy = pos[filho]
            c.create_line(x, y+30, fx, fy-30, fill="#A6B3C7", width=2)
            if binaria and len(no.filhos)==2 and no.id != filho:
                mx, my = (x+fx)/2, (y+fy)/2
                c.create_text(mx+(-10 if idx==0 else 10), my, text="E" if idx==0 else "D", fill=t.MUTED, font=(t.FONTE,8))
    for ident in ordem:
        no = nos[ident]
        x,y = pos[ident]
        tag = f"no_{ident}"
        _caixa(c,x,y,126,60,no.linhas,tag=tag,preenchimento="#E0E7FF" if ident==arvore.raiz else t.PRIMARIA_CLARA)
        if selecionar:
            c.tag_bind(tag,"<Button-1>",lambda _, no=no: selecionar(no))
            c.tag_bind(tag,"<Enter>",lambda _: c.configure(cursor="hand2"))
            c.tag_bind(tag,"<Leave>",lambda _: c.configure(cursor=""))
    diagrama.finalizar()


def desenhar_hash(diagrama, vis):
    diagrama.limpar()
    c = diagrama.canvas
    for i, cadeia in enumerate(vis.buckets):
        y = 35 + i*52
        _caixa(c, 55, y, 58, 36, (str(i),), preenchimento="#F1F5F9", contorno=t.BORDA)
        if not cadeia:
            c.create_text(102,y,text="vazio",anchor="w",fill=t.MUTED,font=(t.FONTE,9))
        for j,(ident,titulo) in enumerate(cadeia):
            x = 175 + j*190
            anterior = 84 if j==0 else x-190+75
            c.create_line(anterior,y,x-75,y,arrow=tk.LAST,fill="#94A3B8",width=1.5)
            curto = titulo if len(titulo)<=18 else titulo[:17]+"…"
            _caixa(c,x,y,150,41,(f"ID {ident}",curto))
        if cadeia:
            x = 175+(len(cadeia)-1)*190
            c.create_text(x+83,y,text="∅",anchor="w",fill=t.MUTED)
    diagrama.finalizar()


def desenhar_grafo(diagrama, vis, destaque=(), selecionar=None):
    diagrama.limpar()
    if not vis.tarefas:
        diagrama.mensagem("Nenhuma tarefa no grafo.")
        return
    c=diagrama.canvas
    ids=[x.id for x in vis.tarefas]
    saidas={i:[] for i in ids}
    entrada={i:0 for i in ids}
    for a,b in vis.arestas:
        saidas[a].append(b); entrada[b]+=1
    niveis={i:0 for i in ids}
    fila=deque(i for i in ids if entrada[i]==0)
    while fila:
        a=fila.popleft()
        for b in saidas[a]:
            niveis[b]=max(niveis[b],niveis[a]+1)
            entrada[b]-=1
            if entrada[b]==0: fila.append(b)
    grupos={}
    for i in ids:
        grupos.setdefault(niveis[i],[]).append(i)
    pos={}
    for nivel, grupo in sorted(grupos.items()):
        for j,i in enumerate(grupo):
            pos[i]=(112+nivel*230,55+j*92)
    for a,b in vis.arestas:
        x,y=pos[a]; fx,fy=pos[b]
        c.create_line(x+87,y,fx-87,fy,arrow=tk.LAST,width=2,fill="#9AA9C0")
    for tarefa in vis.tarefas:
        ident=tarefa.id; x,y=pos[ident]
        curto=tarefa.titulo if len(tarefa.titulo)<=23 else tarefa.titulo[:22]+"…"
        cor, fundo=t.CORES_STATUS[tarefa.status.value]
        if ident in destaque:
            cor,fundo=t.PRIMARIA_ESCURO,"#E0E7FF"
        tag=f"v_{ident}"
        _caixa(c,x,y,174,59,(f"#{ident}  {curto}",tarefa.status.value),fundo,cor,tag)
        if selecionar:
            c.tag_bind(tag,"<Button-1>",lambda _, i=ident: selecionar(i))
            c.tag_bind(tag,"<Enter>",lambda _: c.configure(cursor="hand2"))
            c.tag_bind(tag,"<Leave>",lambda _: c.configure(cursor=""))
    diagrama.finalizar()

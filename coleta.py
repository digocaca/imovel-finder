import csv,io,json,os,re,time,unicodedata,urllib.request,urllib.robotparser
UFS=os.getenv('UFS','SC').split(',')
URL='https://venda-imoveis.caixa.gov.br/listaweb/Lista_imoveis_{}.csv'
UA='ImovelFinder/1.0 (uso pessoal)'
def norm(s): return unicodedata.normalize('NFD',s).encode('ascii','ignore').decode().lower().strip()
def num(s): return float(re.sub(r'[^\d,]','',s).replace(',','.') or 0)
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60).read()
def parse(text):
    rows=list(csv.reader(io.StringIO(text),delimiter=';'))
    i=next(i for i,r in enumerate(rows) if 'cidade' in [norm(c) for c in r])  # falha se vier página de bloqueio
    H=[norm(c) for c in rows[i]]; out=[]
    for r in rows[i+1:]:
        g=lambda k:next((r[j].strip() for j,h in enumerate(H) if k in h and j<len(r)),'')
        if not g('cidade'): continue
        d=g('descricao')
        def area(k):
            m=re.search(r'([\d.]+) de .rea '+k,d); return float(m[1]) if m else 0
        t=norm(d.split(',')[0])
        tipo='Terrenos e lotes' if re.search('terreno|lote|gleba',t) else 'Apartamentos' if 'apartamento' in t else 'Casas' if re.search('casa|sobrado',t) else 'Outros'
        q=re.search(r'(\d+) qto',d)
        out.append(dict(id='cx'+g('do imovel'),title=d.split(',')[0]+' - '+g('endereco'),city=g('cidade'),hood=g('bairro'),uf=g('uf'),type=tipo,
          price=num(g('preco')),appraisal=num(g('avaliacao')),area=area('do terreno') or area('privativa') or area('total'),
          beds=int(q[1]) if q else 0,url=g('link'),source='Caixa: '+g('modalidade'),auction=True))
    return out
def merge(old,new,now):
    db={a['id']:a for a in old}; alerts=[]; ids=set()
    for n in new:
        o=db.get(n['id']); ids.add(n['id'])
        if not o: alerts.append('Novo: %s, %s (R$ %.0f)'%(n['title'],n['city'],n['price'])); o=db[n['id']]={'prices':[[now,n['price']]]}
        elif n['price']<o['price']: alerts.append('Preço reduzido: '+n['title']); o['prices'].append([now,n['price']])
        o.update(n,seen=now,removed=False)
    for k,o in db.items():
        if k not in ids and not o.get('removed'): o['removed']=True; alerts.append('Saiu da lista: '+o['title'])
    return list(db.values()),alerts
def supabase(items):
    u,k=os.getenv('SUPABASE_URL'),os.getenv('SUPABASE_SERVICE_KEY')
    if not(u and k and items): return
    body=json.dumps([{'id':a['id'],'dados':a} for a in items]).encode()
    urllib.request.urlopen(urllib.request.Request(u+'/rest/v1/imoveis',body,{'apikey':k,'Authorization':'Bearer '+k,'Content-Type':'application/json','Prefer':'resolution=merge-duplicates'}),timeout=60)
def main():
    try: prev=json.load(open('data.json',encoding='utf-8'))
    except FileNotFoundError: prev={}
    items=prev.get('imoveis',[]); alerts=prev.get('alertas',[]); status='Integrada e funcionando'
    try:
        new=[a for uf in UFS for a in parse(get(URL.format(uf)).decode('cp1252'))]
        if not new: raise ValueError('lista vazia')
        items,al=merge(items,new,int(time.time())); alerts=(al+alerts)[:200]; det=f'{len(new)} anúncios lidos'
    except Exception as e:
        status='Falha na última consulta'; det=str(e)[:150] or 'resposta não reconhecida (possível bloqueio)'
    fontes=[{'nome':'Caixa','status':status,'detalhe':det}]+[{'nome':n,'status':'Aguardando autorização','detalhe':'Sem conector: exige acordo, API ou feed'} for n in ['OLX','Viva Real e ZAP','Imovelweb','Chaves na Mão','QuintoAndar','Facebook','Imobiliárias','Outros bancos','Leiloeiros']]
    json.dump({'atualizado':time.strftime('%d/%m/%Y %H:%M UTC',time.gmtime()),'fontes':fontes,'imoveis':items,'alertas':alerts},open('data.json','w',encoding='utf-8'),ensure_ascii=False)
    try: supabase(items)
    except Exception as e: print('Supabase falhou:',e)
    print(status,det)
if __name__=='__main__': main()

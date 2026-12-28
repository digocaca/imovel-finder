# Dados SINTÉTICOS: testa a leitura e o histórico, não o acesso à Caixa.
from coleta import parse,merge
t="Lista\n N° do imóvel;UF;Cidade;Bairro;Endereço;Preço;Valor de avaliação;Desconto;Descrição;Modalidade de venda;Link de acesso\n1;SC;BIGUACU;CENTRO;RUA A;100.000,00;200.000,00;50;Casa, 0.00 de área total, 60.00 de área privativa, 360.00 de área do terreno, 2 qto(s);Venda;http://x\n"
a=parse(t); assert a[0]['price']==100000 and a[0]['area']==360 and a[0]['beds']==2
db,al=merge([],a,1); assert len(al)==1
db,al=merge(db,[dict(a[0],price=90000)],2); assert 'reduzido' in al[0]
db,al=merge(db,[],3); assert db[0]['removed']
try: parse('<html>captcha</html>'); raise SystemExit('erro')
except StopIteration: print('testes OK')

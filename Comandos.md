# Comandos do servidor local (0.5.0 Closed Beta)

Comandos que o servidor local entende. Para usar, abra o chat dentro do jogo (Enter), digite o comando
começando com `!` e envie. Mensagens que começam com `!` não vão para o chat público: o servidor as executa
e, quando há resposta, ela aparece no chat como `[Servidor] ...`.

Qualquer personagem pode usar todos os comandos: o servidor é local e não tem contas de GM.

> O cliente de 2005 não mostra acentos latinos no chat (aparece `□`). Digite os comandos sem acento.

## Resumo

| Comando | Outros nomes | O que faz |
|---|---|---|
| `!ir <x> <z>` | `!tp`, `!go` | Teleporta para uma posição do mapa, na altura do terreno |
| `!ir <x> <y> <z>` | `!tp`, `!go` | Teleporta para uma posição exata, com a altura informada |
| `!pos` | `!onde` | Mostra a sua posição atual (`x`, `y`, `z`) |
| `!nivel <n>` | `!level` | Define o nível (1 a 150), zera a EXP e enche HP e MP |
| `!sp <n>` | | Define os pontos de habilidade (元神 / SP) |
| `!dinheiro <n>` | `!money` | Define o dinheiro |
| `!item <id> [qtd]` | | Cria um item na bolsa |
| `!cura` | `!heal` | Enche HP e MP |
| `!armazem` | `!banco` | Abre o armazém em qualquer lugar |
| `!trace` | | Liga/desliga o registro, no log do servidor, de tudo o que o cliente envia (depuração) |

Diferenças em relação à 0.7.2:

- `!ir <id>` e `!locais` não funcionam: o cliente 0.5.0 não tem a lista de destinos (`world_targets.txt`).
  Use coordenadas.
- `!npc` não encontra nada: nesta versão o mundo não tem NPCs nem monstros.
- `!item` cria itens do `elements.data` da 0.5.0, mas **recusa equipamentos e itens de voo** (armas, armaduras,
  ornamentos, espadas voadoras, asas): o formato dos atributos deles na 0.5.0 ainda não foi mapeado, e o
  cliente trava ao receber um equipamento sem atributos. Poções são criadas, mas ainda não curam.

## Pontos de nascimento das raças

São os mesmos pontos do projeto 0.7.2 (tabela de classes do servidor 1.2.6). A altura do terreno da 0.5.0
nesses três pontos é a mesma da 0.7.2.

| Comando | Local | Raça |
|---|---|---|
| `!ir 217.3 218.52 2838.37` | 鹏程客栈, perto de 剑仙城 (nome conferido no minimapa da 0.5.0) | Humanos |
| `!ir -1442 242.16 1383.11` | região de 万化城 | Bárbaros (妖族) |
| `!ir -317.43 218.09 -910.99` | região de 积羽城 | Elfos alados (羽族) |

## Cidades

Pontos de renascimento das cidades, tirados do `maps/world/precinct.clt` da 0.5.0 (o lugar onde o jogo revive
quem morre na região). A altura vai junto porque o ponto de 祖龙城 fica sobre uma construção, 9 m acima do
terreno.

| Comando | Cidade |
|---|---|
| `!ir 1464.88 256.66 1311.92` | 祖龙城 (Cidade do Dragão), dentro da cidade |
| `!ir 1464 1120` | 祖龙城, parte sul da cidade, no chão |
| `!ir 382.62 265.99 3330.3` | 剑仙城 |
| `!ir -1441.27 250.2 1091.86` | 万化城 |
| `!ir -696.29 218.96 -1178.81` | 积羽城 |
| `!ir 2471.61 218.87 3048.12` | 渔村, ponto de renascimento da região de 万劫城 |

## Missões

As missões são as da 0.5.0. Para começar, fale com o 指引者 ao lado do ponto de nascimento dos humanos
(`!ir 220 2850`): ele entrega 1173 小试身手 (nível 1–3) e as missões de caçar 青蚨 e 小食人花. Outros pontos
com missões de nível baixo:

| Comando | NPC | Missões |
|---|---|---|
| `!ir 220 2850` | 指引者 | 小试身手, 消灭青蚨, 消灭小食人花 |
| `!ir 330 3370` | 长老 / 剑仙城卫兵 / 仙石收集商 (剑仙城) | 学习生产技能, 天牛危机, 仙石碎片 |
| `!ir -1450 1390` | 指引者 (万化城) | 初入世界, 初露锋芒 |
| `!ir -320 -900` | 指引者 (积羽城) | 初来乍到, 消灭碧蚨, 消灭食人花苗 |

A missão é entregue ao NPC indicado na janela de missões (ou termina sozinha, quando a missão diz que sim).

## Habilidades

Cada classe começa com uma habilidade (a que não custa nada na 0.5.0): 武侠 虎击, 法师 烈火符, 妖兽 兽王锤,
羽芒 羽箭, 羽灵 清心咒. As outras se aprendem com o mestre da classe, gastando SP e dinheiro:

| Comando | Mestre |
|---|---|
| `!ir 418 3205` | 武侠大师 e 法师大师 (剑仙城) |
| `!ir -1423 955` | 妖兽大师 (万化城) |
| `!ir -727 -1245` | 羽灵大师 (积羽城) |
| `!ir 540 160` | 武侠宗师, 法师宗师, 妖兽宗师, 羽灵宗师 (habilidades de nível alto) |

A 0.5.0 não tem mestre de 羽芒 (arqueiro).

## Coordenadas do mapa do jogo

`!ir <x> <z>` usa as coordenadas do mundo, não os números do minimapa. Para converter as coordenadas do
minimapa (`mapa_x`, `mapa_y`):

```
x = (mapa_x - 400) × 10
z = (mapa_y - 550) × 10
```

Exemplo: o minimapa mostra `421, 833` → `!ir 210 2830`. O comando `!pos` mostra a posição em coordenadas do
mundo, que podem ser usadas direto no `!ir`.

O mundo jogável da Closed Beta é menor que o da 0.7.2: a área desenhada no mapa-múndi (tecla M) é a parte
que existe. Fora dela o terreno é só a moldura escura.

## Itens

Use `!item <id> [quantidade]`. Alguns IDs da 0.5.0 (os nomes vêm do `elements.data` desta versão):

| Comando | Item |
|---|---|
| `!item 1796 10` | 小金创药 (poção de HP pequena; ainda não cura) |
| `!item 2100 5` | 回城香 |
| `!item 3043 5` | 复活卷轴 |
| `!item 3073` | 矿铲 |

## Comandos pelo lado do servidor

- **`IniciarServidor.bat -v`**: abre o servidor registrando cada pacote no log (`server/logs/server.log`).
- **`server/data/admin.txt`**: escreva linhas no formato `<nome do personagem> !<comando>` (ex.:
  `Teste !ir 210 2830`). Em até 1 segundo o servidor executa cada linha como se o personagem tivesse digitado o
  comando e apaga o arquivo. O personagem precisa estar no jogo.

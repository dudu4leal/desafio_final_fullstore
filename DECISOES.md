# Decisões

Este arquivo é seu. Escreva com as suas palavras, em frases curtas, ao longo do desafio. A IA não escreve aqui.

## O que vou implementar

4 specs auditadas, escala gerada pelo próprio sistema, as três preferências estão atendidas, o Otávio em 4x3 e a decisão de solver determinístico em vez de LLM em runtime

## O que mudou em relação ao papel

Tomei a decisão de não usar LLM em runtime por enquanto pelo curto tempo. Prefiro entregar algo funcionando do que pela metade. Se der tempo, implemento. Acabou não dando tempo então não usei LLM, mas fiz o gerador determinístico

Uma ideia que eu tive foi ter um chat com uma IA. Caso alguma mudança mto complexa precisasse ser feita, o lojista poderia explicar pra ela oq precisa e então ela faria a alteração de forma eficiente e eficaz

## Como testei

rodei python -m unittest, 130 testes

também rodei o sistema para fazer os testes. O sistema gera a agenda, sendo possível editá-la. O sistema avisa se tiver alguma inconsistência na escala

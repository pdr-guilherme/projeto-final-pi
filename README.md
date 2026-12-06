# Acervo Musical

![Python](https://img.shields.io/badge/python-%233670A0.svg?style=for-the-badge&logo=python&logoColor=ffdd54)
![Django](https://img.shields.io/badge/django-%23092E20.svg?style=for-the-badge&logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/sqlite-%2307405e.svg?style=for-the-badge&logo=sqlite&logoColor=white)
---

## Sumário

- [Sobre](#sobre)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Como executar](#como-executar)
- [Testes](#testes)

---

## Sobre

Aplicação full stack para um sistema de gerenciamento de acervos musicais, feito em dupla com @sabrisabra como trabalho final da matéria de Programação para Internet.

### Funcionalidades do Projeto

- Cadastro e autenticação de usuários;
- Cadastro e edição de artistas e gravadoras;
- Cadastro e edição de gêneros musicais;
- Cadastro e edição de obras e lançamentos;
- Cadastro e edição de avaliações para lançamentos pelos usuários;
- Gerenciamento de avaliações por moderadores;

### Autores

- **Pedro Guilherme** - [@pdr-guilherme](https://github.com/pdr-guilherme)
- **Sabrina Lílian** - [@sabrisabra](https://github.com/sabrisabra)

---

## Requisitos

- Python 3.12+
- pip / virtualenv

---

## Instalação

```bash
# Clone o repositório
git clone https://github.com/pdr-guilherme/projeto-final-pi.git
cd projeto-final-pi/

# Crie e ative o ambiente virtual
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Instale as dependências
pip install -r requirements.txt

# Execute as migrações
python manage.py migrate

# Popule o banco de dados (opcional, mas recomendado para ambientes de desenvolvimento)
python manage.py popular_acervo
```

---

## Como executar

```bash
# Servidor de desenvolvimento
python manage.py runserver
```

---

## Testes

```bash
# Rodar todos os testes
pytest
```

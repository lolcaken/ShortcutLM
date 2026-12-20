import random


def data():
    rows = []

    def add(q, a):
        rows.append((q, a))

    for s in """hello|hello there
hi|hi there
how are you|i am fine
who are you|i am a model
what is your name|shortcut lm
thank you|you are welcome
good night|sleep well
bye|good bye
what do you like|i like books
what color is snow|white
what color is grass|green
what color is the sky|blue
what is hot|fire
what is cold|ice
what do we drink|water
where do fish live|in water
what do birds do|fly
what melts in heat|ice
why use an umbrella|to stay dry
what happens if it rains|the ground gets wet
what is the capital of france|paris
what is the capital of italy|rome
what is the capital of japan|tokyo
what is the opposite of up|down
what is the opposite of hot|cold
what is the opposite of big|small
what follows night|day
what do cats say|meow
what do dogs say|woof""".splitlines():
        q, a = s.split("|")
        for prefix in ("", "please ", "tell me "):
            add(prefix + q, a)
    for i in range(10):
        for j in range(10):
            add(f"{i} plus {j}", str(i + j))
            if i != j:
                add(f"is {i} bigger than {j}", "yes" if i > j else "no")
    for x in "sam tom mia ben ana joe sue bob".split():
        add("my name is " + x, "hello " + x)
        for y in "red blue green white black yellow pink brown".split():
            add(f"{x} has a {y} ball what color", y)
            add(f"my hat is {y} said {x} what color", y)
        for y in "cat dog bird fish".split():
            add(f"every {y} is an animal {x} is a {y}", x + " is an animal")
            add(f"{x} has a {y} who has it", x)
    for x in "cat dog boy girl bird child man woman".split():
        for y in "runs sleeps eats drinks plays walks jumps".split():
            add("the " + x + " " + y, "it " + y)
    for x in "paper book hat ball shirt bag shoe coat".split():
        for y, z in [("water", "wet"), ("fire", "hot"), ("ice", "cold")]:
            add(f"{x} in {y} gets", z)
    random.Random(42).shuffle(rows)
    return rows[50:], rows[:50]

"""Conversation recovery curriculum. Reuse the first pass rows and frozen teacher alignments."""

from p4.data import *


def enrich(train, valid, v, o):
    rng = random.Random(911)
    held = {norm(q) for n in ("blind", "probes") for _, q, _ in read(n)}
    held.update(norm(q) for q, a in read("dev"))
    held.update(q for q, a in valid)
    pairs = dict(train)

    def add(q, a):
        q = norm(q)
        if q not in held and 0 < len(tokens(q)) <= 23:
            pairs.setdefault(q, a)

    for q, a in list(train):
        if a.startswith("#") or " next " in q:
            continue
        if not any(
            k in q
            for k in [
                "hello",
                "hey",
                "please",
                "well",
                "today",
                "friend",
                "can you tell me",
            ]
        ):
            add("could you " + q, a)
            add("ok " + q + " for me", a)
            add("hmm " + q + " again", a)
            add("i wonder " + q, a)
        if (
            "sky" in q
            or "moon" in q
            or "computer" in q
            or "capital" in q
            or "whats" in q
        ):
            words = tokens(q)
            for _ in range(2):
                i = rng.randrange(len(words))
                if len(words[i]) >= 4:
                    w = words[i]
                    add(" ".join(words[:i] + [w[:2] + w[3:]] + words[i + 1 :]), a)
    for words, ans in [
        (
            "who built you;who made you;who developed you;where do you live;where are you from;do you work offline;can you run offline",
            "I run offline in Apple Shortcuts.",
        ),
        (
            "could we talk;can we have a conversation;help with a question;is there anyone here;are you there;anybody there",
            "Sure! What would you like to know?",
        ),
        (
            "what questions can you answer;what things can i ask you;how do you work;what can you explain;what are your skills;can you talk;what are your features",
            "I can chat and answer simple questions.",
        ),
        (
            "how is it goin;how is it with you;whats new;what s new;what are you up to;yo how are u;how is today;what are you doing;you doing good",
            "I am doing well, thanks!",
        ),
        (
            "hi there friend;morning;greetings there;howdy there;heya;hellooo;heyyy;hii;hai;hi there bot;yo there;hiii;hello bot;greetings to you",
            "Hello! How can I help?",
        ),
        (
            "alright;ok;okay;got it;fine;yes;no;good;right;all right;interesting",
            "What would you like to know?",
        ),
        (
            "what are you named;what do people call you;what is your nickname;your name again;can i get your name",
            "My name is ShortcutLM.",
        ),
        (
            "where does the blue in the sky come from;how is our sky blue;why are skies blue;explain the sky color;why blue skies;why is the sky so blue",
            "Air scatters blue light more than red light.",
        ),
        (
            "i want a fact;what is a fun fact;say something funny;give me something interesting;tell me an interesting thing",
            "An octopus has three hearts.",
        ),
        (
            "how do computers work;what is a computer for;what does the word computer mean;what are computers for;explain how computers work",
            "A computer is a machine that follows instructions and processes data.",
        ),
        (
            "what happens tomorrow;what will happen;what color is my shirt;what is my favorite song;why is my name that;how old am i;what is my age;do you know my name;who am i;what do i like;how much does my house cost;what is my job;what is my secret",
            "I do not know.",
        ),
        (
            "im ok;i am fine;i am good;i feel good;i m doing well;i am happy today",
            "Glad to hear it!",
        ),
        ("sorry;i am sorry;my bad", "It is okay."),
        (
            "can you explain;give an explanation;why is that;how does it work;what does it mean;what is that;why is it so;can you simplify it",
            "What topic should I explain?",
        ),
    ]:
        for q in words.split(";"):
            for pre in ("", "oh ", "hey ", "so ", "please ", "well "):
                add(pre + q, ans)
    for word in [
        "dog",
        "cat",
        "bird",
        "ball",
        "shirt",
        "cup",
        "pen",
        "car",
        "shoe",
        "hair",
        "book",
        "hat",
        "house",
        "name",
        "pet",
        "favorite color",
        "favourite colour",
        "favorite animal",
        "favorite food",
        "bag",
        "friend",
    ]:
        for value in rng.sample(
            "green brown red orange purple blue pink black teal gold rex maya ruby white saffi hot dog apple pizza moon june".split(),
            10,
        ):
            q = "my " + word + " is " + value
            add(q, "Got it.")
            for follow in [
                "what is my " + word,
                "what was my " + word,
                "do you remember my " + word,
                "can you remember my " + word,
                "which color was my " + word,
                "what color is my " + word,
                "what is it",
                "what was the color",
                "what did i just say",
                "what is its name",
            ]:
                if len(tokens(follow)) <= 8:
                    add(q + " next " + follow, "#" + str(2 + len(tokens(follow))))
            for follow in [
                "how are you",
                "what can you do",
                "what is your name",
                "thanks",
            ]:
                add(
                    q + " next " + follow,
                    {
                        "how are you": "I am doing well, thanks!",
                        "what can you do": "I can chat and answer simple questions.",
                        "what is your name": "My name is ShortcutLM.",
                        "thanks": "You are welcome!",
                    }[follow],
                )
        for q in [
            "what color is my ",
            "what is my ",
            "what is the name of my ",
            "do you remember my ",
            "what was my ",
            "what is the color of my ",
        ]:
            add(q + word, "I do not know.")
    numbers = "zero one two three four five six seven eight nine".split()
    for i in range(10):
        for j in range(10):
            for form in [
                "{} plus {}",
                "what is {} plus {}",
                "add {} and {}",
                "how much is {} plus {}",
                "sum of {} and {}",
            ]:
                add(form.format(numbers[i], numbers[j]), str(i + j))
    for j in range(180):
        u = "".join(rng.choices("abcdfghlnoprsuvwyz", k=7))
        for q in rng.sample(
            [
                "what is a {}",
                "what is the {}",
                "what is the capital of {}",
                "what color is {}",
                "where is the {}",
                "is there a {}",
                "why does {} work",
                "who wrote {}",
                "what do you know about {}",
                "what is my {} called",
                "why is {} blue",
                "what is the answer to {}",
            ],
            4,
        ):
            add(q.format(u), "I do not know.")
        add("say " + u + " please", "#2")
        add("my name is " + u, "Nice to meet you!")
        add("i like " + u, "Got it.")
        add("my name is " + u + " next what is my name", "#6")
        add("i like " + u + " next what do i like", "#6")
        add("the word is " + u + " next repeat it", "#4")
    for q, a in rng.sample(list(pairs.items()), 8500):
        if " next " in q or a.startswith("#") and a != "#1":
            continue
        pre = rng.choice(train)[0].split(" next ")[-1]
        add(pre + " next " + q, a)
    rows = list(pairs.items())
    counts = collections.Counter(w for q, a in rows for w in tokens(q))
    v = v + sorted(w for w, c in counts.items() if c >= 3 and w not in v)
    o = o + sorted(set(w for q, a in rows for w in a.split()) - set(o))
    (P / "recovery.jsonl").write_text(
        "".join(json.dumps(x) + "\n" for x in rows[len(train) :])
    )
    return rows, valid, v, o

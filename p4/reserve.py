"""Additional post-selection dialogue test. Never imported in model code."""


def held():
    for i, (person, home, move, pet, skill, friend, theirs) in enumerate(
        [
            ("Jelani", "Uppsala", "Riga", "Gizmo", "tumbling", "Nisha", "polo"),
            ("Tanvi", "Lugano", "Dover", "Boba", "fencing", "Ari", "squash"),
            ("Zelma", "Leeds", "Poznan", "Loki", "parkour", "Nour", "crochet"),
            ("Stellan", "Sendai", "Izmir", "Comet", "caving", "Ona", "origami"),
        ]
    ):
        yield [
            ("greet", "Heyyy how is life today", "hello,hey,hi,good,well"),
            ("statement", f"Anyway my name is {person} actually", "meet,got,hello,hey"),
            ("fact", "Which city is Japan’s national capital today", "tokyo"),
            ("identity", "Could you recall my name now", person),
            (
                "explain",
                "How come the sky is blue in daytime",
                "scatter+blue,scatters+blue",
            ),
            (
                "follow",
                "Could you make that shorter please",
                "light+blue,scatters+blue",
            ),
            ("statement", f"These days I live in {home}", "okay,got,live"),
            ("statement", f"My best friend is called {friend}", "okay,got,meet"),
            ("statement", f"She really likes {theirs}", "got,likes,interesting"),
            ("pronoun", "What is her favorite hobby again", theirs),
            ("statement", f"Actually I now live in {move}", "got,okay,live"),
            ("current", "Where do I live these days then", move),
            ("previous", "Where did I live before the move", home),
            ("statement", f"My pet is named {pet}", "got,nice,pet"),
            ("statement", f"I enjoy {skill} at weekends", "interesting,enjoy,got"),
            ("statement", f"I do not enjoy {theirs} at all", "dislike,got,okay"),
            ("negation", "Which activity did I say I dislike", theirs),
            ("preference", "Which activity do I like on weekends", skill),
            ("entity", "Do you recall what my pet is called", pet),
            ("identity", "And do you know my name still", person),
            ("fact", "By the way what city is the capital of Italy", "rome"),
            ("reason", "What do we get from two plus three", "five,5"),
            (
                "uncertain",
                "How tall was I in May of last year",
                "not know,not sure,don t know,cannot",
            ),
            ("copy", f"Please repeat the word {person}bee", person + "bee"),
            (
                "explain",
                "Could you describe how a computer works",
                "instructions,data,information",
            ),
            (
                "follow",
                "Could you make that shorter please",
                "instructions,data,information",
            ),
            ("current", "Remind me of my current city please", move),
            ("entity", "And what about the name of my pet", pet),
            ("pronoun", "Which sport or hobby did my friend enjoy", theirs),
            ("identity", "At the very start what was my name", person),
        ][: [5, 10, 20, 30][i]]

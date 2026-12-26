"""Frozen multi-turn tests. None of these prompts or targets are passed to training."""
from p4.data import *
def suite():
    people='Zafri Oriel Delwin Kaori Tamsin Linnea'.split()
    cities='Ghent Malmo Braga Lublin Como Tours Dundee Bern Xiamen Nantes Kent Perth'.split()
    choices='archery calligraphy quilting croquet juggling knitting'.split()
    pets='Pebble Cinder Mochi Pippin Pesto Walnut'.split()
    allies='Jori Lake Kit Moss Ravi Zola'.split()
    hobbies='ceramics rowing hockey skating pottery chess'.split()
    colors='crimson indigo lavender ochre turquoise magenta'.split()
    out=[]
    for i,name in enumerate(people):
        pet=pets[i];city=cities[i];town=cities[i+6];activity=choices[i];friend=allies[i];other=hobbies[i];color=colors[i];new=colors[(i+1)%6]
        def q(k,*phrases):return phrases[i%len(phrases)],k
        out.append([
            ('statement',f"Hiya, you can call me {name}.",'meet,got,hello,hey,hi'),
            ('statement',f"I am into {activity} these days.",'like,got,interesting,enjoy'),
            ('explain',"What exactly is a computer for?",'machine+instructions,computer+data,processes+information'),
            ('identity',*q(name.lower(),'Wait, what was my name again?','Can you remember what to call me?','What name did I give you before?')),
            ('preference',*q(activity,'Remind me, what am I into?','Which hobby do I enjoy?','What do I like doing?'))])
        out.append([
            ('statement',f'My dog is named {pet}.','nice,got,pet,dog'),
            ('statement',f'By the way I live in {city}.','got,okay,interesting,city,live'),
            ('fact','Which city is the capital of Germany now?','berlin'),
            ('change',f'Correction, I now live in {town}.','got,okay,city,live'),
            ('statement',f'My favorite color is {color} right now.','got,okay,color'),
            ('reason','How much is 3 plus 5 please?','8,eight'),
            ('entity',*q(pet.lower(),'Remind me of my dog s name please','What did I call my dog earlier?','What was my puppy called again?')),
            ('current',*q(town.lower(),'What city do I live in now?','Where am I living now?','Which city did I move to?')),
            ('previous',*q(city.lower(),'What city did I live in previously?','Where was I living before?','Which city was my old home?')),
            ('attribute',*q(color,'What was my preferred colour?','Which color did I say was my favorite?','What is my favourite color again?'))])
        out.append([
            ('statement',f'My first name is {name}, nice to meet you.','meet,got,hello'),
            ('statement',f'My friend is named {friend}.','nice,got,meet'),
            ('statement',f'She loves {other}.','got,interesting,like,okay'),
            ('statement',f'I really like {activity} myself.','like,interesting,got'),
            ('statement',f'I do not like {other} though.','got,okay,dislike'),
            ('statement',f'My favourite colour is {color}.','got,okay,color'),
            ('explain','Can you explain why our sky looks blue?','scatter+blue,scatters+blue'),
            ('follow','Could you say that more simply for me?','blue+light,scatter+blue'),
            ('statement',f'My cat is called {pet}.','got,nice,cat'),
            ('change',f'Actually my new color is {new}.','got,okay,color'),
            ('fact','Which country has Tokyo as its capital?','japan'),
            ('uncertain','What was my exact height last summer?','not know,not sure,don t know,cannot'),
            ('copy',f'Repeat the word {name}vox.',name.lower()+'vox'),
            ('entity',*q(pet.lower(),'Do you remember the name of my cat?','Tell me my cat s name again','Which name did I give my kitten?')),
            ('pronoun',*q(other,'Do you recall what she likes?','Which activity did my friend like?','And what hobby does she enjoy?')),
            ('negation',*q(other,'What did I say I do not like?','Tell me what I dislike most','What activity do I not enjoy?')),
            ('preference',*q(activity,'What is my own hobby?','Which activity did I like myself?','Tell me which hobby I enjoy')),
            ('current',*q(new,'What is my new favorite color now?','And what is my current colour?','Which color do I like now?')),
            ('previous',*q(color,'Which colour did I like first?','What was my old color before that?','Tell me the color I liked previously')),
            ('identity',*q(name.lower(),'Now can you recall my name?','What is my first name again?','Who am I, what was my name?'))])
    return out
def check():
 used={json.loads(line)[0] for f in ('train','recovery','valid') for line in (P/(f+'.jsonl')).read_text().splitlines()}
 for dialog in suite():
    for g,q,y in dialog:
        assert norm(q) not in used,q
if __name__=='__main__':check()

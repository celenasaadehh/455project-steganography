// Checks the Learn tab's question assistant (static/member4-ask.js): each question, worded the way a student
// might type it, must get the right prepared answer, and off-topic questions must get the "not sure" reply.
// Run: node "Member 4/tests/ask_questions.js"   (also run by test_ask.py)
const path = require('path');
const A = require(path.join(__dirname, '..', 'static', 'member4-ask.js'));

const cases = [['what does steganography mean','what'],['whats stegonography','what'],['difference between stego and encryption','vscrypto'],
 ['what is this app','app'],['how do i use it','use'],['what happens when i click hide','flow'],['how do I get the message back','reveal'],
 ['does the server save my message','server'],['why would anyone hide messages','why'],['how do you hide a message in an image','pichow'],
 ['what is lsb','lsb'],['least significant bit?','lsb'],['why only textured areas','busy'],['explain matrix embedding','matrix'],
 ['groups of 7','matrix'],['what does xor do','xor'],['what is the salt for','salt'],['what is ILAB','header'],
 ['how many bytes can a photo hold','capacity'],['max message size for a picture','capacity'],['can i upload any image size','size'],
 ['what if the photo is a plain white picture','plain'],['png or jpeg which is better','format'],['how does jpeg mode work','jpeg'],
 ['jpeg not working','jpegsetup'],['iphone photos','heic'],['black and white images','grey'],['can people see the change','visible'],
 ['what is psnr','psnr'],['can i use gallery pictures','gallerysafe'],['how is text hidden','texthow'],['which unicode characters','chars'],
 ['does it work with arabic text','arabic'],['where is the secret put in the sentence','where'],['does the sentence get longer','textlonger'],
 ['how long can a text secret be','textcap'],['can i copy paste the text','textsurvive'],['why not synonyms','textwhy'],['bert','bert'],
 ['can hidden text be found by software','textdetect'],['how does the password work','lockhow'],['what is aes gcm','aes'],['what is scrypt','scrypt'],
 ['wrong password','wrong'],['i forgot my pasword','forgot'],['how do i send the password to my friend','share'],['no password option','lockoff'],
 ['is the password stored','pwstored'],['what is a crc','crc'],['birthday attack','birthday'],['can hackers brute force the password','guess'],
 ['how does self destruct work','destruct'],['why does self-destruct need a password','destructlock'],['split into two pictures','split'],
 ['what if someone gets one half only','onehalf'],['message too long for one picture','chain'],['qr code','qr'],['what is in learn','learntab'],
 ['step by step walkthrough','walk'],['what does history show','history'],['does history keep my secret','histprivacy'],['gallery','gallery'],
 ['x-ray','xray'],['testing tab','testingtab'],['dark mode','settings'],['is the site in arabic','arabicui'],['do i need to sign up','account'],
 ['what are the labs','labs'],['chi square','chi'],['can my secret be detected','detect'],['can someone know there is a secret without password','headerweak'],
 ['steganalysis','steganalysis'],['what destroys the secret','breaks'],['can i send it on whatsapp','whatsapp'],['instagram','whatsapp'],
 ['is it undetectable','undetectable'],['how to make it harder to detect','hardening'],['compare with other methods','comparemethods'],
 ['compare to openstego','compareapps'],['limitations','limits'],['who did what','team'],['what language is it written in','tech'],
 ['how do i run it on my laptop','run'],['how many tests','tests'],['which course','course'],['future improvements','future'],
 ['hi','hello'],['thanks','thanks'],['what can i ask','help'],['quiz','quizq'],['does resizing break it','breaks'],
 ['what if i crop the picture','breaks'],['is it secure','undetectable'],['what is a bit','bits'],['what is a cover image','carrier'],
 ['does it check the secret after hiding','verify'],['what if i type the wrong password 5 times','wrong'],['when does the secret expire','destruct'],
 ['how much does text hold','textcap'],['tradeoff capacity security','goals'],
  ['explain stego simply','what'],['is stego the same as cryptography','vscrypto'],['what is the project about','app'],
['steps to hide a message','use'],['how can the receiver read it','reveal'],['are my messages saved on the server','server'],
['how are pixels changed','pichow'],['why the busy parts of the image','busy'],['how many pixels change','matrix'],
['how big can my secret be in a png','capacity'],['tiny images','size'],['should i pick png','format'],['does jpeg compression erase it','jpeg'],
['can i see a difference in the photo','visible'],['which characters are invisible','chars'],['arabic sentence','arabic'],
['will my text look longer','textlonger'],['what if i edit the text','textsurvive'],['why zero width characters','textwhy'],
['encryption used','lockhow'],['what if i enter an incorrect password','wrong'],['lost password','forgot'],['should i email the password with the picture','share'],
['hiding without a password','lockoff'],['are passwords hashed','pwstored'],['checksum','crc'],['collision attack','birthday'],
['make the message expire','destruct'],['split the secret','split'],['spread over several pictures','chain'],['scan with phone','qr'],
['what is in the history tab','history'],['where can i see my past hides','history'],['switch to dark mode','settings'],
['can it be caught by steganalysis tools','detect'],['what happens if i resize the stego image','breaks'],['send through telegram','whatsapp'],
['is it 100% hidden','undetectable'],['weaknesses of the project','limits'],['what is member 4 part','team'],['flask?','tech'],
['run locally','run'],['how was the project tested','tests'],['eece 455','course'],['what would you improve','future'],['hey there','hello'],
  ['send without sharing a password','auto'],['can the server read my message in automatic mode','autotrust'],['what is the inbox','inbox'],
  ['limits of automatic mode','autolimits'],['is it end to end encrypted?','autotrust'],['hide in a video','othermedia'],['should i pick png','format'],
  ['is jpeg easier to detect','jpegdetect'],['which is safer png or jpeg','jpegdetect'],['can a censor destroy it','censor'],['can ai detect it','ml'],['do i have to do learn first','mustlearn'],['is the learn tab mandatory','mustlearn'],
];
const offTopic = ['pizza recipe', 'whats the best pizza', 'weather today', 'asdfgh', 'who is the president', 'tell me a joke', 'how to cook rice'];

let bad = 0;
for (const [q, want] of cases) {
  const got = A.answer(q).entry?.id;
  if (got !== want) { bad++; console.log(`WRONG  "${q}" -> ${got} (expected ${want})`); }
}
for (const q of offTopic) {
  const got = A.answer(q).entry?.id;
  if (got) { bad++; console.log(`WRONG  off-topic "${q}" -> ${got}`); }
}
// every "related" and "read more" link must point somewhere real
const ids = new Set(A.KB.map(e => e.id));
const parts = new Set(['basics','pictures','text','lock','extras','walk','labs','compare','quiz','ask']);
for (const e of A.KB) {
  for (const r of e.rel || []) if (!ids.has(r)) { bad++; console.log(`BROKEN related link ${e.id} -> ${r}`); }
  if (e.part && !parts.has(e.part)) { bad++; console.log(`BROKEN part ${e.id} -> ${e.part}`); }
}
if (ids.size !== A.KB.length) { bad++; console.log('DUPLICATE ids'); }
console.log(`${cases.length + offTopic.length - bad} of ${cases.length + offTopic.length} questions answered correctly; ${A.KB.length} prepared answers.`);
process.exit(bad ? 1 : 0);

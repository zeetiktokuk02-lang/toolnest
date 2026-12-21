#!/usr/bin/env python3
"""GetTool upgrade 21 Dec 2026: theme toggle, smart search, next-tool
suggestions, 20 languages (Urdu-script option removed, Roman Urdu kept),
26 new tools. Transforms the full source (toolwala.html); then run
prerender.py on it to regenerate index-trimmed.html + prerendered/ +
sitemap. Idempotent: refuses to run twice (marker check)."""
import html, json, re, sys
from pathlib import Path

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "workspace/your_files/toolwala/toolwala.html"
s = SRC.read_text(encoding="utf-8")
if "GT_UPGRADE_20261221" in s:
    print("already upgraded, nothing to do"); sys.exit(0)

# id, name, cat, sym, desc_roman, desc_en, fields, run_js, related, next_id, guide, steps
# fields: ("n",k,label,def) ("t",k,label,def) ("ta",k,label,def) ("s",k,label,[[v,l],...],def)
TOOLS = [
 ("cron-parser","Cron Expression Parser","Developer","cron",
  "Cron schedule likho, saada alfaaz mein matlab aur aglay run times dekho.",
  "Cron expression parser — paste a cron schedule and read what it means in plain words, with the next run times.",
  [("t","expr","Cron expression","30 9 * * 1-5")],
  r"""v=>{const p=v.expr.trim().split(/\s+/);if(p.length!==5)return "Cron mein 5 hisse hote hain: minute hour day-of-month month day-of-week. Maslan: 30 9 * * 1-5";
   const names=[["minute",0,59],["hour",0,23],["day of month",1,31],["month",1,12],["day of week",0,7]];
   const dow=["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];
   function parse(f,lo,hi){const out=new Set();for(const part of f.split(",")){const st=part.split("/");const step=st[1]?parseInt(st[1]):1;
     let a=lo,b=hi;if(st[0]!=="*"){const r=st[0].split("-");a=parseInt(r[0]);b=r[1]!==undefined?parseInt(r[1]):a;}
     if(isNaN(a)||isNaN(b)||step<1)return null;for(let x=a;x<=b;x+=step)if(x>=lo&&x<=hi)out.add(x);}return out;}
   const sets=p.map((f,i)=>parse(f,names[i][1],names[i][2]));
   if(sets.some(x=>!x||!x.size))return "Cron expression sahi nahi lag rahi — numbers aur ranges check karo.";
   const desc=sets.map((set,i)=>{const vals=[...set].sort((a,b)=>a-b);
     if(vals.length===names[i][2]-names[i][1]+1)return "every "+names[i][0];
     const show=i===4?vals.map(x=>dow[x]).join(", "):vals.join(", ");
     return names[i][0]+" = "+show;}).join("\n");
   const runs=[];const d=new Date();d.setSeconds(0,0);d.setMinutes(d.getMinutes()+1);
   for(let i=0;i<60*24*370&&runs.length<5;i++){const domOk=sets[2].has(d.getDate()),dowOk=sets[4].has(d.getDay())||(d.getDay()===0&&sets[4].has(7));
     const dayOk=(p[2]==="*"&&p[4]==="*")?true:(p[2]==="*"?dowOk:(p[4]==="*"?domOk:(domOk||dowOk)));
     if(sets[0].has(d.getMinutes())&&sets[1].has(d.getHours())&&sets[3].has(d.getMonth()+1)&&dayOk)
       runs.push(d.toLocaleString("en-GB",{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}));
     d.setMinutes(d.getMinutes()+1);}
   return "Matlab:\n"+desc+"\n\nAglay 5 run (tumharay device ke time par):\n"+(runs.join("\n")||"Ek saal mein koi run nahi mila.");}""",
  ["timestamp","timezone","regex-tester","json-formatter"],"timestamp",
  "The cron expression parser turns a five-field cron schedule into plain words and lists the next five times it will run on your device's clock. It understands stars, lists, ranges and step values such as */15, and it follows the standard cron rule for day-of-month and day-of-week: when both are restricted, the job runs when either one matches. Worked example: 30 9 * * 1-5 means 09:30 on Monday to Friday, and the parser shows the coming weekday mornings so you can sanity-check a backup, report or reminder job before you save it on a server.",
  "Paste the five-field cron expression|Read the plain-words meaning field by field|Check the next five run times against what you expected"),
 ("sql-formatter","SQL Formatter","Developer","SQL",
  "SQL query ko saaf suthra format karo — keywords baray, har hissa alag line par.",
  "SQL formatter — tidy a SQL query with uppercase keywords and one clause per line, ready to read or share.",
  [("ta","sql","SQL query","select id,name from users where age>18 and city='Lahore' order by name")],
  r"""v=>{let q=v.sql.trim().replace(/\s+/g," ");if(!q)return "SQL query likho.";
   const kw=["SELECT DISTINCT","INSERT INTO","DELETE FROM","GROUP BY","ORDER BY","LEFT JOIN","RIGHT JOIN","INNER JOIN","OUTER JOIN","UNION ALL","SELECT","FROM","WHERE","AND","OR","JOIN","ON","HAVING","LIMIT","OFFSET","VALUES","SET","UPDATE","UNION","CASE","WHEN","THEN","ELSE","END"];
   kw.forEach(k=>{q=q.replace(new RegExp("\\b"+k.replace(/ /g,"\\s+")+"\\b","gi"),k);});
   q=q.replace(/\s+(FROM|WHERE|GROUP BY|ORDER BY|HAVING|LIMIT|OFFSET|LEFT JOIN|RIGHT JOIN|INNER JOIN|OUTER JOIN|JOIN|UNION ALL|UNION|VALUES|SET)\b/g,"\n$1");
   q=q.replace(/\s+(AND|OR)\b/g,"\n  $1");
   q=q.replace(/,\s*/g,",\n  ");
   return q;}""",
  ["json-formatter","regex-tester","csv-to-json","xml-formatter"],"json-formatter",
  "The SQL formatter takes a cramped one-line query and lays it out with uppercase keywords, one clause per line and conditions indented, so a WHERE clause with several AND and OR parts can be read at a glance. It does not run the query or connect to any database; the text never leaves your browser. Worked example: select id,name from users where age>18 and city='Lahore' becomes a SELECT line, a FROM line, a WHERE line and an indented AND line, which makes a missing comma or bracket far easier to spot before the query goes into code or a report.",
  "Paste the SQL query|Copy the formatted result|Check strings and brackets before running it anywhere"),
 ("xml-formatter","XML Formatter & Validator","Developer","XML",
  "XML ko indent karke saaf karo, ghalti ho to bata bhi dega.",
  "XML formatter and validator — pretty-print XML with indentation and get a clear error if the markup is broken.",
  [("ta","xml","XML","<users><user id=\"1\"><name>Ali</name></user></users>")],
  r"""v=>{const src=v.xml.trim();if(!src)return "XML likho.";
   const doc=new DOMParser().parseFromString(src,"text/xml");
   const err=doc.querySelector("parsererror");
   if(err)return "XML mein ghalti hai:\n"+err.textContent.trim().split("\n")[0];
   function fmt(node,depth){const pad="  ".repeat(depth);
     if(node.nodeType===3){const t=node.nodeValue.trim();return t?pad+t+"\n":"";}
     if(node.nodeType!==1)return "";
     const attrs=[...node.attributes].map(a=>" "+a.name+"=\""+a.value+"\"").join("");
     const kids=[...node.childNodes].filter(k=>k.nodeType===1||(k.nodeType===3&&k.nodeValue.trim()));
     if(!kids.length)return pad+"<"+node.tagName+attrs+"/>\n";
     if(kids.length===1&&kids[0].nodeType===3)return pad+"<"+node.tagName+attrs+">"+kids[0].nodeValue.trim()+"</"+node.tagName+">\n";
     return pad+"<"+node.tagName+attrs+">\n"+kids.map(k=>fmt(k,depth+1)).join("")+pad+"</"+node.tagName+">\n";}
   return fmt(doc.documentElement,0).trim();}""",
  ["json-formatter","csv-to-json","html-entities","sql-formatter"],"json-formatter",
  "The XML formatter parses your markup in the browser, reports the first error if tags are mismatched or attributes are broken, and otherwise prints the document with two-space indentation so nested elements line up. Nothing is uploaded, which matters when the XML is a config file or an API response. Worked example: a one-line users document with a nested user and name element comes back as a small tree where the name sits inside the user element, making it obvious whether an element was closed in the right place before you send the file on.",
  "Paste the XML|Fix any error the parser reports|Copy the indented result"),
 ("csv-to-json","CSV to JSON Converter","Developer","CSV",
  "CSV table ko JSON mein badlo — pehli line headings banegi.",
  "CSV to JSON converter — turn a CSV table into JSON objects using the first row as keys, entirely in your browser.",
  [("ta","csv","CSV data","name,city,age\nAli,Lahore,25\nSara,Karachi,30")],
  r"""v=>{const lines=v.csv.trim().split(/\r?\n/).filter(x=>x.trim());if(lines.length<2)return "CSV mein heading wali line aur kam az kam ek data line chahiye.";
   function row(line){const out=[];let cur="",q=false;for(let i=0;i<line.length;i++){const c=line[i];
     if(q){if(c==='"'){if(line[i+1]==='"'){cur+='"';i++;}else q=false;}else cur+=c;}
     else if(c==='"')q=true;else if(c===","){out.push(cur);cur="";}else cur+=c;}out.push(cur);return out.map(x=>x.trim());}
   const head=row(lines[0]);
   const objs=lines.slice(1).map(l=>{const cells=row(l),o={};
     head.forEach((h,i)=>{const raw=cells[i]===undefined?"":cells[i];
       o[h]=raw!==""&&isFinite(Number(raw))?Number(raw):raw;});return o;});
   return JSON.stringify(objs,null,2);}""",
  ["json-to-csv","json-formatter","xml-formatter","sql-formatter"],"json-formatter",
  "The CSV to JSON converter reads the first row as keys and turns every following row into a JSON object, converting plain numbers into JSON numbers and respecting quoted cells that contain commas. It is handy when a spreadsheet export has to become test data or an API payload, and the data stays on your device. Worked example: name,city,age followed by Ali,Lahore,25 produces an object with name Ali, city Lahore and age 25 as a number, ready to paste into code or a JSON formatter to check the shape before use.",
  "Paste CSV with a heading row|Check numbers and quoted cells|Copy the JSON or open it in the JSON formatter"),
 ("json-to-csv","JSON to CSV Converter","Developer","JSON",
  "JSON list ko CSV table mein badlo, Excel mein khul jayegi.",
  "JSON to CSV converter — turn a JSON array of objects into a CSV table you can open in Excel or Sheets.",
  [("ta","json","JSON array","[{\"name\":\"Ali\",\"city\":\"Lahore\",\"age\":25},{\"name\":\"Sara\",\"city\":\"Karachi\",\"age\":30}]")],
  r"""v=>{let data;try{data=JSON.parse(v.json);}catch(e){return "JSON sahi nahi hai: "+e.message;}
   if(!Array.isArray(data)||!data.length||typeof data[0]!=="object")return "JSON array chahiye jismein objects hon, maslan [{\"name\":\"Ali\"}].";
   const keys=[];data.forEach(o=>Object.keys(o).forEach(k=>{if(!keys.includes(k))keys.push(k);}));
   const cell=x=>{const t=x===null||x===undefined?"":typeof x==="object"?JSON.stringify(x):String(x);
     return /[",\n]/.test(t)?'"'+t.replace(/"/g,'""')+'"':t;};
   return [keys.join(",")].concat(data.map(o=>keys.map(k=>cell(o[k])).join(","))).join("\n");}""",
  ["csv-to-json","json-formatter","json-diff","xml-formatter"],"csv-to-json",
  "The JSON to CSV converter takes an array of objects, collects every key it finds as a column, and writes a CSV table with proper quoting for values that contain commas or quotes. Save the result as a .csv file and it opens in Excel or Google Sheets. Worked example: two objects with name, city and age become a heading row plus two data rows, so an API response can be handed to someone who only wants a spreadsheet, without uploading the data to a converter site or writing a quick script for a one-off job.",
  "Paste a JSON array of objects|Copy the CSV text|Save it as a .csv file or paste it into a spreadsheet"),
 ("text-diff","Text Diff Checker","Text","diff",
  "Do text ka farq line by line dekho — kya add hua, kya hata.",
  "Text diff checker — compare two texts line by line and see exactly which lines were added or removed.",
  [("ta","a","Pehla text (A)","Ali Lahore gaya\nSara Karachi gayi\nAhmed ghar raha"),
   ("ta","b","Doosra text (B)","Ali Lahore gaya\nSara Islamabad gayi\nAhmed ghar raha\nFatima bhi aayi")],
  r"""v=>{const A=v.a.split("\n"),B=v.b.split("\n");
   const dp=Array.from({length:A.length+1},()=>new Array(B.length+1).fill(0));
   for(let i=A.length-1;i>=0;i--)for(let j=B.length-1;j>=0;j--)
     dp[i][j]=A[i]===B[j]?dp[i+1][j+1]+1:Math.max(dp[i+1][j],dp[i][j+1]);
   const out=[];let i=0,j=0,add=0,del=0;
   while(i<A.length&&j<B.length){if(A[i]===B[j]){out.push("  "+A[i]);i++;j++;}
     else if(dp[i+1][j]>=dp[i][j+1]){out.push("- "+A[i]);del++;i++;}
     else{out.push("+ "+B[j]);add++;j++;}}
   while(i<A.length){out.push("- "+A[i]);del++;i++;}
   while(j<B.length){out.push("+ "+B[j]);add++;j++;}
   return out.join("\n")+"\n\n"+add+" line add, "+del+" line remove hui.";}""",
  ["json-diff","word-counter","find-replace","clean-text"],"find-replace",
  "The text diff checker compares two versions line by line using a longest-common-subsequence match, marking added lines with a plus and removed lines with a minus while unchanged lines stay plain. It is the quick way to see what changed between two drafts, two lists or two config files without installing anything, and both texts stay in your browser. Worked example: if the second version changes one city name and adds a final line, the diff shows the old line removed, the new line added, and a count of one addition and one removal at the end.",
  "Paste the first version in box A and the second in box B|Read plus lines as additions and minus lines as removals|Copy the diff if you need to share what changed"),
 ("reading-time","Reading Time Calculator","Text","min",
  "Text parhne mein kitna waqt lagega — alfaaz aur reading speed se.",
  "Reading time calculator — how long a text takes to read aloud or silently, from its word count.",
  [("ta","text","Text","GetTool par har tool muft hai aur browser mein chalta hai."),
   ("n","wpm","Parhne ki raftaar (alfaaz fi minute)",200)],
  r"""v=>{const words=v.text.trim()?v.text.trim().split(/\s+/).length:0;
   const chars=v.text.length,wpm=v.wpm>0?v.wpm:200;
   const mins=words/wpm,secs=Math.round(mins*60);
   const speak=words/130;
   return "Alfaaz: "+fmt0(words)+"\nCharacters: "+fmt0(chars)+"\n\nKhamoshi se parhna ("+fmt0(wpm)+" wpm): takreeban "+(secs<60?secs+" second":fmt(mins,1)+" minute")+"\nBol kar parhna (130 wpm): takreeban "+fmt(speak,1)+" minute\n\nNote: Aam banda 200-250 alfaaz fi minute parhta hai; mushkil text par raftaar kam ho jati hai.";}""",
  ["word-counter","typing-speed-test","keyword-density","text-diff"],"word-counter",
  "The reading time calculator counts the words in your text and divides by a reading speed you choose, giving both silent reading time and a slower read-aloud estimate. Bloggers use it for the minutes-read label, and presenters use it to check whether a script fits a slot. Worked example: a 1,000-word article at 200 words per minute takes about five minutes to read silently and nearer eight minutes spoken aloud, so if the slot is five minutes the script needs cutting before recording, not faster talking on the day.",
  "Paste the text|Set your reading speed if you know it|Use the spoken estimate for scripts and presentations"),
 ("keyword-density","Keyword Density Checker","Text","%",
  "Text mein konsa lafz kitni baar aaya — SEO keyword density dekho.",
  "Keyword density checker — see how often each word appears in a text and its percentage, for SEO checks.",
  [("ta","text","Text","GTA 6 clips daily. Best GTA 6 moments and GTA 6 gameplay clips for fans.")],
  r"""v=>{const words=v.text.toLowerCase().match(/[a-z0-9']+/g)||[];
   if(!words.length)return "Text likho.";
   const stop=new Set("the a an and or of to in is are for on with as at by it this that from be was were will would can could has have had not but".split(" "));
   const freq={};words.forEach(w=>{if(!stop.has(w))freq[w]=(freq[w]||0)+1;});
   const top=Object.entries(freq).sort((a,b)=>b[1]-a[1]).slice(0,15);
   return "Kul alfaaz: "+fmt0(words.length)+"\n\nSab se zyada aane walay alfaaz:\n"+
     top.map(([w,c])=>w+" — "+c+" baar ("+fmt(c/words.length*100,1)+"%)").join("\n")+
     "\n\nNote: Keyword 1-2% ke aas paas natural lagta hai; zyada bharne se text spam lag sakta hai.";}""",
  ["word-counter","word-frequency","hashtag-generator","caption-formatter"],"hashtag-generator",
  "The keyword density checker counts every word in a text, ignores common stop words, and lists the most frequent terms with their percentage of the whole. Writers use it to confirm a target keyword appears often enough to be clear but not so often that the page reads stuffed. Worked example: in a short paragraph where GTA appears three times out of twenty words, the density is fifteen percent, far above the natural one to two percent range, which tells you to rewrite some sentences with natural alternatives instead of repeating the keyword.",
  "Paste the article or caption text|Check the top words and their percentages|Rewrite any keyword that looks stuffed"),
 ("binary-text","Binary Text Converter","Developer","01",
  "Text ko binary (0 aur 1) mein badlo, ya binary ko wapas text mein.",
  "Binary text converter — turn text into binary code and decode binary back into readable text.",
  [("ta","text","Text ya binary","Hello"),
   ("s","mode","Tareeqa",[["enc","Text se binary"],["dec","Binary se text"]],"enc")],
  r"""v=>{if(v.mode==="enc"){const bytes=new TextEncoder().encode(v.text);
     return [...bytes].map(b=>b.toString(2).padStart(8,"0")).join(" ");}
   const parts=v.text.trim().split(/\s+/).filter(Boolean);
   if(parts.some(p=>!/^[01]{1,8}$/.test(p)))return "Binary mein sirf 0 aur 1 hon, har byte alag. Maslan: 01001000 01101001";
   try{return new TextDecoder().decode(new Uint8Array(parts.map(p=>parseInt(p,2))));}
   catch(e){return "Binary decode nahi hua — bytes check karo.";}}""",
  ["base64","base-converter","morse","caesar"],"base64",
  "The binary text converter encodes text as space-separated eight-bit bytes using UTF-8, so Urdu, emoji and accented letters survive the round trip, and decodes binary back into readable text with a clear error if a group contains anything other than zeros and ones. Students use it to see how computers store letters, and puzzle makers use it for coded messages. Worked example: Hello becomes five byte groups starting 01001000 for the letter H, and pasting those groups back in decode mode returns Hello exactly, which proves the encoding before you share it.",
  "Choose text-to-binary or binary-to-text|Paste the text or the byte groups|Copy the result"),
 ("color-contrast","Color Contrast Checker","Developer","Aa",
  "Text aur background ke rang ka contrast check karo — parhna asaan hai ya nahi.",
  "Color contrast checker — test text and background colours against WCAG contrast ratios for readability.",
  [("t","fg","Text ka rang (hex)","#0e2018"),("t","bg","Background ka rang (hex)","#ffffff")],
  r"""v=>{function lum(hex){const m=hex.trim().replace("#","");if(!/^[0-9a-f]{6}$/i.test(m))return null;
     const c=[0,2,4].map(i=>parseInt(m.substr(i,2),16)/255).map(x=>x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4));
     return 0.2126*c[0]+0.7152*c[1]+0.0722*c[2];}
   const a=lum(v.fg),b=lum(v.bg);if(a===null||b===null)return "Rang hex mein likho, maslan #0e2018 aur #ffffff.";
   const ratio=(Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
   const grade=ratio>=7?"AAA — behtareen":ratio>=4.5?"AA — aam text ke liye theek":ratio>=3?"Sirf baray text (heading) ke liye theek":"Bohot kam — parhna mushkil hoga";
   return "Contrast ratio: "+fmt(ratio,2)+" : 1\nGrade: "+grade+"\n\nWCAG usool: aam text ke liye kam az kam 4.5:1, baray heading ke liye 3:1, behtareen (AAA) 7:1.";}""",
  ["color-converter","color-palette","gradient-generator","box-shadow"],"color-palette",
  "The color contrast checker computes the WCAG contrast ratio between a text colour and its background from their relative luminance, then grades the pair for normal text, large headings and the stricter AAA level. Designers use it before shipping a button or caption style that looks fine on a bright monitor but fails on a phone in sunlight. Worked example: near-black green text on white gives a ratio well above seven to one, which passes AAA, while light grey text on white often falls below three to one and should be darkened before anyone has to squint at it.",
  "Enter the text colour as hex|Enter the background colour as hex|Aim for at least 4.5 to 1 for body text"),
 ("css-clamp","CSS Clamp Generator","Developer","clamp",
  "Responsive font size ke liye CSS clamp() bana do — mobile se desktop tak smooth.",
  "CSS clamp generator — build a fluid clamp() value for font sizes that scale smoothly between screen widths.",
  [("n","minSize","Sab se chhota size (px)",16),("n","maxSize","Sab se bara size (px)",32),
   ("n","minW","Chhoti screen chorai (px)",360),("n","maxW","Bari screen chorai (px)",1200)],
  r"""v=>{if(v.maxW<=v.minW)return "Bari screen ki chorai chhoti se zyada honi chahiye.";
   const slope=(v.maxSize-v.minSize)/(v.maxW-v.minW);
   const intercept=v.minSize-slope*v.minW;
   const vw=slope*100;
   const rem=x=>fmt(x/16,3)+"rem";
   return "font-size: clamp("+rem(v.minSize)+", "+rem(intercept)+" + "+fmt(vw,3)+"vw, "+rem(v.maxSize)+");\n\nMatlab: "+fmt0(v.minW)+"px screen par "+fmt0(v.minSize)+"px, "+fmt0(v.maxW)+"px screen par "+fmt0(v.maxSize)+"px, beech mein smooth barhta hai. Us se chhoti/bari screen par size ruk jata hai.";}""",
  ["css-units","box-shadow","gradient-generator","color-contrast"],"css-units",
  "The CSS clamp generator builds a fluid font-size value from a minimum size, a maximum size and the screen widths where each should apply, solving the slope and intercept so the size scales smoothly in between and stops at both ends. It replaces a pile of media queries with one declaration. Worked example: 16px at a 360px phone and 32px at a 1200px desktop produces a clamp with a rem minimum, a rem-plus-vw middle term and a rem maximum, which you can paste into a heading rule and resize the browser to watch it grow without jumps.",
  "Enter the smallest and largest font sizes|Enter the screen widths they belong to|Paste the clamp value into your CSS"),
 ("border-radius","Border Radius Generator","Developer","◜",
  "CSS border-radius ki qeemat bana do — konay kitne gol hon.",
  "Border radius generator — build the CSS border-radius value for rounded corners, uniform or per corner.",
  [("n","tl","Upar-bayein kona (px)",16),("n","tr","Upar-dayein kona (px)",16),
   ("n","br","Neeche-dayein kona (px)",16),("n","bl","Neeche-bayein kona (px)",16)],
  r"""v=>{const vals=[v.tl,v.tr,v.br,v.bl].map(x=>Math.max(0,x));
   const allSame=vals.every(x=>x===vals[0]);
   const css=allSame?"border-radius: "+vals[0]+"px;":"border-radius: "+vals.map(x=>x+"px").join(" ")+";";
   return css+"\n\nTartib: upar-bayein, upar-dayein, neeche-dayein, neeche-bayein. Gol daira (circle) ke liye 50% istemal hota hai.";}""",
  ["box-shadow","css-clamp","css-units","gradient-generator"],"box-shadow",
  "The border radius generator turns four corner values into the shortest correct CSS declaration, collapsing to a single value when all corners match and otherwise listing them in the standard top-left, top-right, bottom-right, bottom-left order. It saves remembering which corner comes third when a card needs only its top corners rounded. Worked example: 16, 16, 0 and 0 produces a four-value radius that rounds the top of a card sitting flush against a panel below it, while 16 on every corner collapses to the simple one-value form used across most interfaces.",
  "Enter each corner radius in pixels|Copy the generated declaration|Use 50 percent for a full circle"),
]
TOOLS += [
 ("invoice-generator","Invoice Generator","Rozana","INV",
  "Saada invoice bana do — naam, cheezein, qeemat aur total ke saath, copy karke bhej do.",
  "Invoice generator — make a plain-text invoice with items, quantities and total that you can copy and send.",
  [("t","from","Apna / dukaan ka naam","GetTool Store"),("t","to","Customer ka naam","Ali Raza"),
   ("ta","items","Cheezein (har line: naam, miqdaar, qeemat)","Mobile cover, 2, 800\nCharger, 1, 1500"),
   ("n","tax","Tax (%)",0),("n","delivery","Delivery charges (Rs)",0)],
  r"""v=>{const rows=v.items.split("\n").map(x=>x.trim()).filter(Boolean).map(line=>{
     const p=line.split(",").map(x=>x.trim());
     const price=parseFloat(p[p.length-1])||0,qty=parseFloat(p[p.length-2])||1;
     const name=p.slice(0,-2).join(", ")||p[0]||"Item";
     return {name,qty,price,total:qty*price};});
   if(!rows.length)return "Cheezein likho, har line mein: naam, miqdaar, qeemat.";
   const sub=rows.reduce((a,r)=>a+r.total,0),tax=sub*v.tax/100,total=sub+tax+v.delivery;
   const today=new Date().toLocaleDateString("en-GB",{day:"numeric",month:"long",year:"numeric"});
   return "INVOICE\n"+v.from+"\nDate: "+today+"\nBill to: "+v.to+"\n--------------------------------\n"+
     rows.map(r=>r.name+"  x"+fmt0(r.qty)+"  @ Rs "+fmt(r.price)+"  = Rs "+fmt(r.total)).join("\n")+
     "\n--------------------------------\nSubtotal: Rs "+fmt(sub)+
     (v.tax>0?"\nTax ("+fmt(v.tax)+"%): Rs "+fmt(tax):"")+
     (v.delivery>0?"\nDelivery: Rs "+fmt(v.delivery):"")+
     "\nTOTAL: Rs "+fmt(total)+"\n\nShukriya!";}""",
  ["bill-split","tax-gst","cv-maker","whatsapp-link-generator"],"whatsapp-link-generator",
  "The invoice generator builds a clean plain-text invoice from your shop name, the customer name and one line per item in name, quantity, price form, then adds tax and delivery if you enter them. Plain text is deliberate: it pastes cleanly into WhatsApp, SMS or email where a PDF is overkill, and nothing is uploaded. Worked example: two mobile covers at Rs 800 and one charger at Rs 1,500 give a subtotal of Rs 3,100, and with Rs 200 delivery the total line reads Rs 3,300, ready to copy and send to the customer.",
  "Enter your name and the customer name|List items as name, quantity, price per line|Copy the invoice into WhatsApp or email"),
 ("break-even","Break-Even Calculator","Paisay","BE",
  "Kitni cheezein bechni hain ke kharcha poora ho jaye — break-even point nikalo.",
  "Break-even calculator — how many units you must sell before fixed costs are covered and profit starts.",
  [("n","fixed","Mahana fixed kharcha (Rs) — kiraya, tankhwah waghera",100000),
   ("n","price","Ek cheez ki farokht qeemat (Rs)",1000),
   ("n","cost","Ek cheez ki laagat (Rs)",600)],
  r"""v=>{const margin=v.price-v.cost;
   if(margin<=0)return "Farokht qeemat laagat se zyada honi chahiye, warna har farokht par nuqsan hoga.";
   const units=Math.ceil(v.fixed/margin);
   return "Har cheez par munafa (contribution): Rs "+fmt(margin)+"\nBreak-even: "+fmt0(units)+" cheezein mahana\nRozana takreeban: "+fmt(units/30,1)+" cheezein\nBreak-even farokht: Rs "+fmt(units*v.price)+"\n\nIs se zyada har farokht par Rs "+fmt(margin)+" munafa bane ga (fixed kharcha nikalne ke baad).";}""",
  ["profit-margin","roi-calculator","loan-emi","salary"],"roi-calculator",
  "The break-even calculator divides your monthly fixed costs, such as rent and salaries, by the contribution from each sale, which is selling price minus unit cost, to find how many units must sell before profit begins. It also shows the daily pace and the sales value at break-even. Worked example: fixed costs of Rs 100,000 with a Rs 400 contribution per item need 250 sales a month, about eight a day; selling 300 instead leaves fifty contributions, or Rs 20,000, as profit before any other costs you have not listed.",
  "Enter monthly fixed costs|Enter selling price and unit cost|Compare the required units with what you actually sell"),
 ("roi-calculator","ROI Calculator","Paisay","ROI",
  "Sarmaya kaari par munafa kitne percent hua — ROI nikalo.",
  "ROI calculator — return on investment as a percentage and annualised rate from cost, gain and time.",
  [("n","invest","Sarmaya (Rs)",100000),("n","gain","Wapas mila / qeemat ab (Rs)",135000),
   ("n","years","Waqt (saal)",2)],
  r"""v=>{if(v.invest<=0)return "Sarmaya ki raqam likho.";
   const profit=v.gain-v.invest,roi=profit/v.invest*100;
   const annual=v.years>0?(Math.pow(v.gain/v.invest,1/v.years)-1)*100:0;
   return "Munafa: Rs "+fmt(profit)+(profit<0?" (nuqsan)":"")+"\nROI: "+fmt(roi,1)+"%\nSaalana sharah (annualised): "+fmt(annual,1)+"% fi saal\n\nNote: ROI mein risk, tax aur mehngai (inflation) shamil nahi — sirf raqam ka farq hai.";}""",
  ["break-even","compound-interest","profit-margin","inflation-calculator"],"inflation-calculator",
  "The ROI calculator compares what you put in with what you got back, showing profit, total return on investment as a percentage, and the annualised rate so a two-year gain can be compared with a one-year offer. It deliberately leaves out risk, tax and inflation, and says so. Worked example: Rs 100,000 growing to Rs 135,000 over two years is a Rs 35,000 profit and thirty-five percent ROI, which annualises to about sixteen percent a year, a fairer number to set against a bank deposit or another business offer.",
  "Enter the amount invested|Enter what it is worth now|Use the annualised rate to compare offers of different lengths"),
 ("mortgage-calculator","Mortgage Calculator","Paisay","Home",
  "Ghar ke loan ki mahana qist, kul sood aur kul adaigi ka hisaab.",
  "Mortgage calculator — monthly payment, total interest and total cost of a home loan from price, deposit and rate.",
  [("n","price","Ghar ki qeemat (Rs)",15000000),("n","down","Down payment (Rs)",3000000),
   ("n","rate","Sood ki sharah saalana (%)",13),("n","years","Muddat (saal)",20)],
  r"""v=>{const loan=Math.max(0,v.price-v.down),r=v.rate/1200,m=Math.round(v.years*12);
   if(loan<=0)return "Down payment ghar ki qeemat se kam honi chahiye.";
   if(m<=0)return "Muddat sahi likho.";
   const pay=r===0?loan/m:loan*r*Math.pow(1+r,m)/(Math.pow(1+r,m)-1);
   return "Loan raqam: Rs "+fmt(loan)+"\nMahana qist: Rs "+fmt(pay)+"\nQistein: "+fmt0(m)+"\nKul adaigi: Rs "+fmt(pay*m)+"\nKul sood: Rs "+fmt(pay*m-loan)+"\n\nNote: Ye andaza hai — bank fees, insurance aur tax alag honge. Qist aam tor par tankhwah ke 40% se zyada nahi honi chahiye.";}""",
  ["loan-emi","emi-vs-rent","salary","pakistan-income-tax"],"emi-vs-rent",
  "The mortgage calculator subtracts your down payment from the house price, then works out the monthly payment, total interest and total repaid over the full term at the rate you enter. Seeing total interest beside the monthly figure is the point: a small rate difference or five extra years changes the real cost of the house by lakhs. Worked example: a Rs 15 million house with Rs 3 million down leaves a Rs 12 million loan; at thirteen percent over twenty years the payment is roughly Rs 140,000 a month and total interest exceeds the loan itself, which is why a bigger deposit matters.",
  "Enter house price and down payment|Enter the bank rate and term in years|Compare total interest, not only the monthly payment"),
 ("inflation-calculator","Inflation Calculator","Paisay","CPI",
  "Mehngai se paisay ki qeemat kitni kam hui — aaj ke rupay kal kitne ke honge.",
  "Inflation calculator — what an amount will be worth in future, and what a past amount equals today.",
  [("n","amt","Raqam (Rs)",100000),("n","rate","Mehngai ki sharah saalana (%)",8),
   ("n","years","Saal",5)],
  r"""v=>{const future=v.amt*Math.pow(1+v.rate/100,v.years);
   const power=v.amt/Math.pow(1+v.rate/100,v.years);
   return "Aaj ke Rs "+fmt(v.amt)+" ki khareed taqat "+fmt0(v.years)+" saal baad takreeban Rs "+fmt(power)+" ke barabar reh jayegi ("+fmt(v.rate)+"% mehngai par).\n\nWohi cheez jo aaj Rs "+fmt(v.amt)+" ki hai, "+fmt0(v.years)+" saal baad takreeban Rs "+fmt(future)+" ki ho sakti hai.\n\nNote: Mehngai har saal badalti hai — ye seedha andaza hai.";}""",
  ["roi-calculator","compound-interest","savings-goal","salary"],"savings-goal",
  "The inflation calculator shows both directions of rising prices: what today's money will buy after a number of years at a steady inflation rate, and what a product costing that amount today may cost then. It is the missing half of most savings decisions, because cash under a mattress quietly loses buying power. Worked example: Rs 100,000 at eight percent inflation for five years buys only about Rs 68,000 worth of today's goods, while a Rs 100,000 item could cost about Rs 147,000, which is why idle savings need a return above inflation to stand still.",
  "Enter the amount|Enter an inflation rate and years|Compare with the return your savings actually earn"),
 ("cover-letter","Cover Letter Generator","Rozana","CV",
  "Naukri ke liye cover letter bana do — naam, ohda aur tajurba likho, letter tayyar.",
  "Cover letter generator — draft a job application cover letter from your name, the role and your experience.",
  [("t","name","Tumhara naam","Ali Raza"),("t","role","Ohda (job title)","Sales Executive"),
   ("t","company","Company ka naam","ABC Traders"),("n","years","Tajurba (saal)",3),
   ("t","skill","Sab se bari khoobi / skill","customer dealing aur target poora karna")],
  r"""v=>{const today=new Date().toLocaleDateString("en-GB",{day:"numeric",month:"long",year:"numeric"});
   return today+"\n\nDear Hiring Manager,\n\nI am writing to apply for the position of "+v.role+" at "+v.company+". With "+fmt0(v.years)+" years of experience, my strongest area is "+v.skill+", and I would welcome the chance to bring that to your team.\n\nIn my previous work I have learned to be punctual, honest with customers and calm under pressure. I am a quick learner, comfortable with mobile and computer tools, and I take responsibility for finishing what I start.\n\nI would be grateful for an interview at your convenience. Thank you for considering my application.\n\nYours sincerely,\n"+v.name+"\n\nNote: Bhejne se pehle apna phone number aur shehar naam ke neeche likh do, aur ek line company ke baare mein apni taraf se add karo.";}""",
  ["cv-maker","invoice-generator","word-counter","typing-speed-test"],"cv-maker",
  "The cover letter generator drafts a polite one-page application letter from your name, the job title, the company, your years of experience and your strongest skill, with a reminder to add your phone number and one personal line about the company before sending. It is a starting draft, not a finished letter, and it says so. Worked example: a sales executive with three years of experience applying to a trading company gets a dated letter that names the role, leads with customer dealing as the strength, and closes by asking for an interview, ready to copy into an email or print with a CV.",
  "Enter your name, the role and the company|Name your strongest skill in plain words|Add your phone number and one personal line before sending"),
 ("youtube-title","YouTube Title Generator","Rozana","YT",
  "Video ke topic se YouTube title ke khayal bana do — click walay, jhootay nahi.",
  "YouTube title generator — title ideas for a video topic that invite clicks without misleading viewers.",
  [("t","topic","Video ka topic","GTA 6 prison escape"),("t","audience","Kis ke liye hai","GTA fans")],
  r"""v=>{const t=v.topic.trim();if(!t)return "Topic likho.";
   const cap=t.charAt(0).toUpperCase()+t.slice(1);
   const ideas=[cap+" — Full Guide","I Tried "+cap+" (Honest Result)","5 Things Nobody Tells You About "+cap,
     cap+" Explained in 5 Minutes","Stop Doing "+cap+" Wrong","What Happens When You Try "+cap+"?",
     cap+" for Beginners — Start Here","The Truth About "+cap,cap+" — Before and After",
     "Why Everyone Is Talking About "+cap];
   return ideas.map((x,i)=>(i+1)+". "+x).join("\n")+
     "\n\nNote: Title wohi rakho jo video mein asal mein hai — jhoota title click to la sakta hai, lekin log foran chhor dete hain aur channel ko nuqsan hota hai. 50-60 characters ke andar rakho taake mobile par poora dikhe.";}""",
  ["youtube-thumbnail","youtube-transcript","hashtag-generator","instagram-caption"],"hashtag-generator",
  "The YouTube title generator turns a topic into ten honest title patterns: a full guide, a tried-it result, a mistakes warning, a beginner entry point and a before-and-after, among others. The patterns invite a click by promising a clear payoff, and the tool warns against titles the video does not deliver, because misleading titles lose viewers in the first seconds and hurt the channel. Worked example: a GTA 6 prison escape topic produces options from a full guide to five things nobody tells you, and the right choice is whichever one the actual footage honestly supports.",
  "Enter the video topic in a few words|Pick the pattern your footage honestly delivers|Keep the final title under about sixty characters"),
 ("instagram-caption","Instagram Caption Generator","Rozana","IG",
  "Photo ya reel ke liye caption ke khayal bana do, hashtags ke saath.",
  "Instagram caption generator — caption ideas with hashtags for a photo or reel topic.",
  [("t","topic","Photo / reel ka topic","sunset at the beach"),("t","mood","Mood",[["fun","Funny"],["calm","Calm"],["proud","Proud"],["motivate","Motivational"]],"calm")],
  r"""v=>{const t=v.topic.trim();if(!t)return "Topic likho.";
   const tags="#"+t.toLowerCase().replace(/[^a-z0-9 ]/g,"").split(/\s+/).filter(Boolean).join(" #");
   const lines={fun:["POV: "+t+" and nobody was ready 😄","When "+t+" goes exactly as planned… almost."],
     calm:["Slow moments, "+t+". 🌅","Breathing in the calm of "+t+"."],
     proud:["Hard work looks like this: "+t+". 💪","One more step done — "+t+"."],
     motivate:["Start today. "+t+" is proof it works. 🔥","No excuses — "+t+"."]}[v.mood]||[];
   return lines.join("\n")+"\n\n"+tags+" #pakistan #daily #reels\n\nNote: Caption apni asal baat se badal lo — copy-paste caption log pehchan lete hain. Hashtags 5-10 kaafi hain.";}""",
  ["hashtag-generator","caption-formatter","youtube-title","fancy-text"],"hashtag-generator",
  "The Instagram caption generator offers two caption lines in the mood you choose, funny, calm, proud or motivational, plus hashtags built from your topic words. It is a spark for the blank-caption moment, with a reminder to rewrite in your own words because copy-paste captions are easy to spot. Worked example: a beach sunset topic in a calm mood produces a slow-moments line and hashtags from the topic, which you can personalise with the place name and who was there before posting, keeping the hashtag count in the sensible five to ten range.",
  "Enter the photo or reel topic|Choose the mood|Rewrite the line in your own words before posting"),
 ("ppi-calculator","PPI Calculator — Screen Density","Photo & Video","PPI",
  "Screen ki PPI (pixels per inch) nikalo — resolution aur size se.",
  "PPI calculator — screen pixel density from resolution and diagonal size, for phones, laptops and monitors.",
  [("n","w","Resolution chorai (pixels)",1920),("n","h","Resolution unchai (pixels)",1080),
   ("n","diag","Screen size (inch, diagonal)",15.6)],
  r"""v=>{if(v.diag<=0)return "Screen size inch mein likho.";
   const ppi=Math.sqrt(v.w*v.w+v.h*v.h)/v.diag;
   const grade=ppi>=400?"Bohot tez (flagship phone jaisi)":ppi>=250?"Tez aur saaf":ppi>=150?"Aam istemal ke liye theek":"Pixel nazar aa sakte hain";
   return "PPI: "+fmt(ppi,0)+" pixels per inch\nGrade: "+grade+"\n\nNote: Zyada PPI matlab zyada saaf text. Phone aam tor par 300-500 PPI, laptop 130-220 PPI hota hai.";}""",
  ["aspect-ratio","image-resizer","dpi-calculator","fps-calculator"],"aspect-ratio",
  "The PPI calculator divides the diagonal pixel count of a screen by its diagonal size in inches to give pixels per inch, the number that decides how crisp text looks. It grades the result from flagship-phone sharpness down to visible pixels. Worked example: a 1920 by 1080 laptop panel at 15.6 inches works out near 141 PPI, fine for everyday work, while the same resolution squeezed into a phone-sized screen would be far denser; comparing PPI is fairer than comparing resolution alone when two screens differ in size.",
  "Enter the resolution in pixels|Enter the diagonal size in inches|Compare PPI, not resolution alone, across screen sizes"),
 ("audio-file-size","Audio File Size Calculator","Photo & Video","MB",
  "Audio file kitni bari hogi — bitrate aur waqt se andaza lagao.",
  "Audio file size calculator — estimate MP3 or recording size from bitrate and length before you record or send.",
  [("n","mins","Waqt (minute)",60),("n","kbps","Bitrate (kbps) — MP3 aam tor par 128 ya 320",128)],
  r"""v=>{const mb=v.kbps*1000/8*v.mins*60/1000000;
   return "Andaza size: "+fmt(mb,1)+" MB\nFi minute: "+fmt(mb/Math.max(v.mins,1),2)+" MB\n\nNote: 128 kbps MP3 ek ghante mein takreeban 58 MB, 320 kbps takreeban 144 MB hota hai. WhatsApp par bhejne se pehle size dekh lo.";}""",
  ["video-size","download-time","image-compress-to-size","youtube-transcript"],"download-time",
  "The audio file size calculator multiplies bitrate by length to estimate how large a recording or MP3 will be, which matters before a long voice note, podcast or lecture recording meets a slow connection or a full phone. Worked example: sixty minutes at 128 kbps is about 58 megabytes, while the same hour at 320 kbps is roughly 144 megabytes; hearing the difference on phone speakers is unlikely, so the smaller file is usually the right choice for speech, and the calculator shows the per-minute cost to make that trade-off obvious.",
  "Enter the length in minutes|Enter the bitrate in kbps|Choose the smallest bitrate that still sounds clear"),
 ("protein-calculator","Protein Calculator","Sehat","g",
  "Rozana kitna protein chahiye — wazan aur maqsad ke hisaab se.",
  "Protein calculator — daily protein target in grams from body weight and goal, with common food portions.",
  [("n","kg","Wazan (kg)",70),
   ("s","goal","Maqsad",[["normal","Aam sehat"],["muscle","Muscle banana"],["lose","Wazan kam karna"]],"muscle")],
  r"""v=>{const per=v.goal==="muscle"?2.0:v.goal==="lose"?1.8:1.0;
   const total=v.kg*per;
   return "Rozana protein ka hadaf: takreeban "+fmt(total,0)+" gram\n("+fmt(per,1)+" gram fi kg wazan)\n\nAam khanon mein protein:\nAnda (1 bara): 6g\nDoodh (1 glass): 8g\nChicken breast (100g): 31g\nDaal paki hui (1 katori): 9g\nDahi (1 katori): 10g\n\nNote: Ye aam andaza hai, tibbi mashwara nahi. Gurday ki bemari ho to doctor se poochho.";}""",
  ["calorie","bmi-calculator","water-intake","ideal-weight"],"calorie",
  "The protein calculator sets a daily gram target from your body weight and goal: about one gram per kilogram for general health, higher for building muscle or losing weight while keeping muscle. It lists common Pakistani food portions so the target becomes meals instead of an abstract number. Worked example: a 70 kilogram person training for muscle gets a target near 140 grams a day, which the portion list shows is roughly chicken, eggs, milk, daal and dahi spread across meals, not one huge serving. It is general information, not medical advice.",
  "Enter your weight in kilograms|Choose your goal|Spread the target across meals using the portion list"),
 ("sleep-calculator","Sleep Calculator","Sehat","Zzz",
  "Kab sona hai ya kab uthna hai — 90 minute ke sleep cycle ke hisaab se.",
  "Sleep calculator — bedtime and wake-up times based on ninety-minute sleep cycles so you wake up fresher.",
  [("t","wake","Uthne ka waqt (24h, maslan 06:30)","06:30")],
  r"""v=>{const m=v.wake.trim().match(/^(\d{1,2}):(\d{2})$/);
   if(!m)return "Waqt is tarah likho: 06:30";
   const wake=(+m[1])*60+(+m[2]);
   const fmtT=x=>{x=((x%1440)+1440)%1440;const h=Math.floor(x/60),mm=x%60;
     const ap=h<12?"AM":"PM";const h12=h%12===0?12:h%12;
     return h12+":"+(mm<10?"0":"")+mm+" "+ap;};
   const opts=[6,5,4].map(c=>fmtT(wake-c*90-15)+"  ("+c+" cycle, "+fmt(c*1.5,1)+" ghante neend)");
   return "Agar "+fmtT(wake)+" uthna hai to in waqton par so jao:\n"+opts.join("\n")+
     "\n\nNote: Sone mein lagne walay 15 minute shamil hain. 5-6 cycle (7.5-9 ghante) aam tor par behtar rehte hain.";}""",
  ["pomodoro","timer","world-clock","protein-calculator"],"pomodoro",
  "The sleep calculator works backwards from your wake-up time in ninety-minute sleep cycles, adding fifteen minutes to fall asleep, so your alarm lands at the end of a cycle instead of in deep sleep. It offers six, five and four cycle options with the total hours for each. Worked example: waking at 6:30 in the morning suggests bedtimes near 9:15 or 10:45 at night for nine or seven and a half hours; most adults do best with five or six cycles, and a consistent wake time matters more than one perfect night.",
  "Enter your wake-up time|Pick the bedtime that gives five or six cycles|Keep the wake time consistent every day"),
 ("meeting-cost","Meeting Cost Calculator","Rozana","Rs",
  "Meeting par kitna kharcha aaya — logon ki tankhwah aur waqt se.",
  "Meeting cost calculator — what a meeting really costs from attendees, their hourly pay and its length.",
  [("n","people","Kitne log",6),("n","hourly","Aam fi ghanta ujrat (Rs)",1500),
   ("n","mins","Meeting ka waqt (minute)",60)],
  r"""v=>{const cost=v.people*v.hourly*v.mins/60;
   return "Meeting ka kharcha: Rs "+fmt(cost)+"\nFi minute: Rs "+fmt(cost/Math.max(v.mins,1))+"\nHar banday ka waqt: "+fmt0(v.mins)+" minute (kul "+fmt(v.people*v.mins/60,1)+" ghante)\n\nNote: Agar yehi meeting har haftay ho to saal ka kharcha takreeban Rs "+fmt(cost*52)+" bane ga.";}""",
  ["work-hours","salary","invoice-generator","study-planner"],"work-hours",
  "The meeting cost calculator multiplies attendees by their average hourly pay and the meeting length, then shows the cost per minute and what the same meeting costs across a year of weekly repeats. It is a polite way to ask whether everyone needs to be in the room and whether an hour is really needed. Worked example: six people at Rs 1,500 an hour for sixty minutes cost Rs 9,000, and weekly that is about Rs 468,000 a year, which often makes a thirty-minute agenda or a written update look very attractive.",
  "Enter attendees and average hourly pay|Enter the meeting length|Check the yearly figure before making it weekly"),
 ("retirement-calculator","Retirement Savings Calculator","Paisay","60",
  "Retirement tak kitni bachat jama hogi — mahana bachat aur munafa se.",
  "Retirement savings calculator — how monthly saving grows by retirement age at an expected annual return.",
  [("n","age","Abhi umar",25),("n","retire","Retirement ki umar",60),
   ("n","monthly","Mahana bachat (Rs)",20000),("n","ret","Saalana munafa (%)",10),
   ("n","have","Abhi kitna jama hai (Rs)",0)],
  r"""v=>{const years=Math.max(0,v.retire-v.age),r=v.ret/1200,m=years*12;
   let bal=v.have;for(let i=0;i<m;i++)bal=bal*(1+r)+v.monthly;
   const put=v.have+v.monthly*m;
   return "Waqt: "+fmt0(years)+" saal ("+fmt0(m)+" mahine)\nKul jama ki hui raqam: Rs "+fmt(put)+"\nRetirement par andaza raqam: Rs "+fmt(bal)+"\nMunafa (compound): Rs "+fmt(bal-put)+"\n\nNote: Munafa pakka nahi hota aur mehngai qeemat kam karegi — ye sirf andaza hai. Jaldi shuru karna sab se bari taqat hai.";}""",
  ["compound-interest","savings-goal","inflation-calculator","salary"],"compound-interest",
  "The retirement savings calculator compounds a monthly saving from your current age to retirement age at an expected annual return, separating what you paid in from what compounding added. Its real lesson is time: starting early beats saving more later. Worked example: Rs 20,000 a month from age twenty-five to sixty at ten percent grows to a sum where the compound part is many times the deposits, while starting at thirty-five with the same monthly amount ends far behind, which is why the calculator shows both figures side by side. Returns are not guaranteed and inflation reduces buying power.",
  "Enter your age and retirement age|Enter monthly saving and expected return|Try starting five years earlier to see the difference"),
]

# ---- 20 languages: en, roman, hi + these 17 (Urdu-script option removed) ----
LANGS = [("en","English"),("roman","Roman Urdu"),("hi","हिन्दी"),("ar","العربية"),
 ("es","Español"),("zh","中文"),("fr","Français"),("de","Deutsch"),("pt","Português"),
 ("ru","Русский"),("tr","Türkçe"),("ja","日本語"),("ko","한국어"),("it","Italiano"),
 ("nl","Nederlands"),("pl","Polski"),("id","Bahasa Indonesia"),("ms","Bahasa Melayu"),
 ("bn","বাংলা"),("vi","Tiếng Việt")]
LOCALES = {"ar":"ar-EG","es":"es-ES","zh":"zh-CN","fr":"fr-FR","de":"de-DE","pt":"pt-BR",
 "ru":"ru-RU","tr":"tr-TR","ja":"ja-JP","ko":"ko-KR","it":"it-IT","nl":"nl-NL","pl":"pl-PL",
 "id":"id-ID","ms":"ms-MY","bn":"bn-BD","vi":"vi-VN"}
# core UI strings per language (rest falls back to English via tUI)
UI = {
"ar":{"navTools":"كل الأدوات","navCurrency":"العملات","navAssistant":"المساعد","heroTitle":'GetTool — {n} <span class="hl">أداة مجانية</span> في مكان واحد.',"heroLead":"أدوات مجانية بدون تسجيل: أسعار العملات، حاسبات، أدوات PDF وصور ونصوص — تعمل في متصفحك وملفاتك لا تُرفع أبداً.","searchPh":"ابحث عن أداة…","searchBtn":"بحث","statTools":"أداة مجانية","statCurrencies":"عملة","statLanguages":"لغة","convTitle":"محول العملات","convAmount":"المبلغ","convFrom":"من","convTo":"إلى","allTools":"كل الأدوات المجانية ({n})","allToolsSub":"اختر فئة أو ابحث في الأعلى.","empty":"لم يتم العثور على أداة. جرّب كلمة أخرى.","catsTitle":"تصفح حسب الفئة","catsSub":"اضغط على فئة لعرض أدواتها.","catTools":"{n} أداة","topTitle":"أفضل الأدوات","browseAll":"تصفح كل الأدوات ({n})","copyResult":"نسخ النتيجة","resultPh":"ستظهر نتيجتك هنا…","copied":"تم النسخ ✓","close":"إغلاق","toolsInCat":"أدوات {cat}:","all":"الكل","countTools":"تم العثور على {n} أداة","faqLink":"الأسئلة وأدلة الأدوات ←","introTitle":"صُنع لباكستان وجنوب آسيا"},
"es":{"navTools":"Herramientas","navCurrency":"Monedas","navAssistant":"Asistente","heroTitle":'GetTool — {n} <span class="hl">herramientas gratis</span> en un solo lugar.',"heroLead":"Herramientas gratis sin registro: cambio de moneda, calculadoras, PDF, fotos y texto — funcionan en tu navegador y tus archivos nunca se suben.","searchPh":"Buscar una herramienta…","searchBtn":"Buscar","statTools":"Herramientas gratis","statCurrencies":"Monedas","statLanguages":"Idiomas","convTitle":"Conversor de moneda","convAmount":"Cantidad","convFrom":"De","convTo":"A","allTools":"Todas las herramientas gratis ({n})","allToolsSub":"Elige una categoría o busca arriba.","empty":"No se encontró ninguna herramienta. Prueba otra palabra.","catsTitle":"Explorar por categoría","catsSub":"Toca una categoría para ver sus herramientas.","catTools":"{n} herramientas","topTitle":"Herramientas destacadas","browseAll":"Ver las {n} herramientas","copyResult":"Copiar resultado","resultPh":"Tu resultado aparecerá aquí…","copied":"Copiado ✓","close":"Cerrar","toolsInCat":"Herramientas de {cat}:","all":"Todo","countTools":"{n} herramientas encontradas","faqLink":"Preguntas y guías →","introTitle":"Hecho para Pakistán y Asia del Sur"},
"zh":{"navTools":"全部工具","navCurrency":"货币","navAssistant":"助手","heroTitle":'GetTool — {n} 个<span class="hl">免费在线工具</span>，一站搞定。',"heroLead":"免费工具，无需注册：货币兑换、计算器、PDF、图片和文本工具——全部在浏览器中运行，文件永不上传。","searchPh":"搜索工具…","searchBtn":"搜索","statTools":"免费工具","statCurrencies":"货币","statLanguages":"语言","convTitle":"货币转换器","convAmount":"金额","convFrom":"从","convTo":"到","allTools":"全部免费工具（{n}）","allToolsSub":"选择类别或在上方搜索。","empty":"未找到工具，请换个词试试。","catsTitle":"按类别浏览","catsSub":"点按类别查看工具。","catTools":"{n} 个工具","topTitle":"热门工具","browseAll":"浏览全部 {n} 个工具","copyResult":"复制结果","resultPh":"结果将显示在这里…","copied":"已复制 ✓","close":"关闭","toolsInCat":"{cat} 工具：","all":"全部","countTools":"找到 {n} 个工具","faqLink":"问题与工具指南 →","introTitle":"为巴基斯坦和南亚而做"},
"fr":{"navTools":"Outils","navCurrency":"Devises","navAssistant":"Assistant","heroTitle":'GetTool — {n} <span class="hl">outils gratuits</span> au même endroit.',"heroLead":"Outils gratuits sans inscription : devises, calculatrices, PDF, photos et texte — dans votre navigateur, vos fichiers ne sont jamais envoyés.","searchPh":"Rechercher un outil…","searchBtn":"Chercher","statTools":"Outils gratuits","statCurrencies":"Devises","statLanguages":"Langues","convTitle":"Convertisseur de devises","convAmount":"Montant","convFrom":"De","convTo":"Vers","allTools":"Tous les outils gratuits ({n})","allToolsSub":"Choisissez une catégorie ou cherchez ci-dessus.","empty":"Aucun outil trouvé. Essayez un autre mot.","catsTitle":"Parcourir par catégorie","catsSub":"Touchez une catégorie pour voir ses outils.","catTools":"{n} outils","topTitle":"Outils populaires","browseAll":"Voir les {n} outils","copyResult":"Copier le résultat","resultPh":"Votre résultat apparaîtra ici…","copied":"Copié ✓","close":"Fermer","toolsInCat":"Outils {cat} :","all":"Tout","countTools":"{n} outils trouvés","faqLink":"Questions et guides →","introTitle":"Conçu pour le Pakistan et l'Asie du Sud"},
"de":{"navTools":"Alle Tools","navCurrency":"Währungen","navAssistant":"Assistent","heroTitle":'GetTool — {n} <span class="hl">kostenlose Tools</span> an einem Ort.',"heroLead":"Kostenlose Tools ohne Anmeldung: Währungen, Rechner, PDF, Fotos und Text — im Browser, deine Dateien werden nie hochgeladen.","searchPh":"Tool suchen…","searchBtn":"Suchen","statTools":"Kostenlose Tools","statCurrencies":"Währungen","statLanguages":"Sprachen","convTitle":"Währungsrechner","convAmount":"Betrag","convFrom":"Von","convTo":"Nach","allTools":"Alle kostenlosen Tools ({n})","allToolsSub":"Kategorie wählen oder oben suchen.","empty":"Kein Tool gefunden. Anderes Wort versuchen.","catsTitle":"Nach Kategorie","catsSub":"Kategorie antippen, um Tools zu sehen.","catTools":"{n} Tools","topTitle":"Top-Tools","browseAll":"Alle {n} Tools ansehen","copyResult":"Ergebnis kopieren","resultPh":"Dein Ergebnis erscheint hier…","copied":"Kopiert ✓","close":"Schließen","toolsInCat":"{cat}-Tools:","all":"Alle","countTools":"{n} Tools gefunden","faqLink":"Fragen & Anleitungen →","introTitle":"Gemacht für Pakistan & Südasien"},
"pt":{"navTools":"Ferramentas","navCurrency":"Moedas","navAssistant":"Assistente","heroTitle":'GetTool — {n} <span class="hl">ferramentas grátis</span> num só lugar.',"heroLead":"Ferramentas grátis sem cadastro: moedas, calculadoras, PDF, fotos e texto — no seu navegador, seus arquivos nunca são enviados.","searchPh":"Buscar ferramenta…","searchBtn":"Buscar","statTools":"Ferramentas grátis","statCurrencies":"Moedas","statLanguages":"Idiomas","convTitle":"Conversor de moedas","convAmount":"Valor","convFrom":"De","convTo":"Para","allTools":"Todas as ferramentas grátis ({n})","allToolsSub":"Escolha uma categoria ou busque acima.","empty":"Nenhuma ferramenta encontrada. Tente outra palavra.","catsTitle":"Explorar por categoria","catsSub":"Toque numa categoria para ver as ferramentas.","catTools":"{n} ferramentas","topTitle":"Ferramentas em destaque","browseAll":"Ver as {n} ferramentas","copyResult":"Copiar resultado","resultPh":"Seu resultado aparecerá aqui…","copied":"Copiado ✓","close":"Fechar","toolsInCat":"Ferramentas de {cat}:","all":"Tudo","countTools":"{n} ferramentas encontradas","faqLink":"Perguntas e guias →","introTitle":"Feito para o Paquistão e o Sul da Ásia"},
"ru":{"navTools":"Все инструменты","navCurrency":"Валюты","navAssistant":"Помощник","heroTitle":'GetTool — {n} <span class="hl">бесплатных инструментов</span> в одном месте.',"heroLead":"Бесплатные инструменты без регистрации: валюты, калькуляторы, PDF, фото и текст — в браузере, файлы никогда не загружаются.","searchPh":"Найти инструмент…","searchBtn":"Найти","statTools":"Бесплатных инструментов","statCurrencies":"Валют","statLanguages":"Языков","convTitle":"Конвертер валют","convAmount":"Сумма","convFrom":"Из","convTo":"В","allTools":"Все бесплатные инструменты ({n})","allToolsSub":"Выберите категорию или ищите выше.","empty":"Инструмент не найден. Попробуйте другое слово.","catsTitle":"По категориям","catsSub":"Нажмите категорию, чтобы увидеть инструменты.","catTools":"{n} инструментов","topTitle":"Популярные инструменты","browseAll":"Все {n} инструментов","copyResult":"Копировать результат","resultPh":"Результат появится здесь…","copied":"Скопировано ✓","close":"Закрыть","toolsInCat":"Инструменты: {cat}","all":"Все","countTools":"Найдено инструментов: {n}","faqLink":"Вопросы и руководства →","introTitle":"Сделано для Пакистана и Южной Азии"},
"tr":{"navTools":"Tüm Araçlar","navCurrency":"Para Birimleri","navAssistant":"Asistan","heroTitle":'GetTool — {n} <span class="hl">ücretsiz araç</span> tek yerde.',"heroLead":"Kayıt olmadan ücretsiz araçlar: para birimi, hesaplayıcılar, PDF, fotoğraf ve metin — tarayıcınızda çalışır, dosyalarınız yüklenmez.","searchPh":"Araç ara…","searchBtn":"Ara","statTools":"Ücretsiz araç","statCurrencies":"Para birimi","statLanguages":"Dil","convTitle":"Para Birimi Dönüştürücü","convAmount":"Tutar","convFrom":"Kaynak","convTo":"Hedef","allTools":"Tüm ücretsiz araçlar ({n})","allToolsSub":"Kategori seçin veya yukarıdan arayın.","empty":"Araç bulunamadı. Başka kelime deneyin.","catsTitle":"Kategoriye göre","catsSub":"Araçları görmek için kategoriye dokunun.","catTools":"{n} araç","topTitle":"Öne çıkan araçlar","browseAll":"{n} aracın tümü","copyResult":"Sonucu kopyala","resultPh":"Sonucunuz burada görünecek…","copied":"Kopyalandı ✓","close":"Kapat","toolsInCat":"{cat} araçları:","all":"Tümü","countTools":"{n} araç bulundu","faqLink":"Sorular ve kılavuzlar →","introTitle":"Pakistan ve Güney Asya için yapıldı"},
"ja":{"navTools":"すべてのツール","navCurrency":"通貨","navAssistant":"アシスタント","heroTitle":'GetTool — {n} 個の<span class="hl">無料ツール</span>をひとつに。',"heroLead":"登録不要の無料ツール：通貨換算、計算機、PDF、写真、テキスト——ブラウザで動作し、ファイルはアップロードされません。","searchPh":"ツールを検索…","searchBtn":"検索","statTools":"無料ツール","statCurrencies":"通貨","statLanguages":"言語","convTitle":"通貨コンバーター","convAmount":"金額","convFrom":"変換元","convTo":"変換先","allTools":"無料ツール一覧（{n}）","allToolsSub":"カテゴリを選ぶか上部で検索してください。","empty":"ツールが見つかりません。別の言葉をお試しください。","catsTitle":"カテゴリ別","catsSub":"カテゴリをタップしてツールを表示。","catTools":"{n} 個のツール","topTitle":"人気ツール","browseAll":"全 {n} ツールを見る","copyResult":"結果をコピー","resultPh":"結果がここに表示されます…","copied":"コピーしました ✓","close":"閉じる","toolsInCat":"{cat} ツール：","all":"すべて","countTools":"{n} 個のツールが見つかりました","faqLink":"質問とガイド →","introTitle":"パキスタンと南アジアのために"},
"ko":{"navTools":"모든 도구","navCurrency":"통화","navAssistant":"도우미","heroTitle":'GetTool — {n}개의 <span class="hl">무료 도구</span>를 한곳에.',"heroLead":"가입 없는 무료 도구: 환율, 계산기, PDF, 사진, 텍스트 — 브라우저에서 실행되며 파일은 업로드되지 않습니다.","searchPh":"도구 검색…","searchBtn":"검색","statTools":"무료 도구","statCurrencies":"통화","statLanguages":"언어","convTitle":"환율 변환기","convAmount":"금액","convFrom":"에서","convTo":"으로","allTools":"모든 무료 도구 ({n})","allToolsSub":"카테고리를 선택하거나 위에서 검색하세요.","empty":"도구를 찾을 수 없습니다. 다른 단어를 시도하세요.","catsTitle":"카테고리별 보기","catsSub":"카테고리를 눌러 도구를 보세요.","catTools":"도구 {n}개","topTitle":"인기 도구","browseAll":"도구 {n}개 모두 보기","copyResult":"결과 복사","resultPh":"결과가 여기에 표시됩니다…","copied":"복사됨 ✓","close":"닫기","toolsInCat":"{cat} 도구:","all":"전체","countTools":"도구 {n}개 찾음","faqLink":"질문과 가이드 →","introTitle":"파키스탄과 남아시아를 위해"},
"it":{"navTools":"Strumenti","navCurrency":"Valute","navAssistant":"Assistente","heroTitle":'GetTool — {n} <span class="hl">strumenti gratuiti</span> in un unico posto.',"heroLead":"Strumenti gratuiti senza registrazione: valute, calcolatrici, PDF, foto e testo — nel browser, i file non vengono mai caricati.","searchPh":"Cerca uno strumento…","searchBtn":"Cerca","statTools":"Strumenti gratuiti","statCurrencies":"Valute","statLanguages":"Lingue","convTitle":"Convertitore di valute","convAmount":"Importo","convFrom":"Da","convTo":"A","allTools":"Tutti gli strumenti gratuiti ({n})","allToolsSub":"Scegli una categoria o cerca sopra.","empty":"Nessuno strumento trovato. Prova un'altra parola.","catsTitle":"Sfoglia per categoria","catsSub":"Tocca una categoria per vedere gli strumenti.","catTools":"{n} strumenti","topTitle":"Strumenti popolari","browseAll":"Vedi tutti i {n} strumenti","copyResult":"Copia risultato","resultPh":"Il risultato apparirà qui…","copied":"Copiato ✓","close":"Chiudi","toolsInCat":"Strumenti {cat}:","all":"Tutto","countTools":"{n} strumenti trovati","faqLink":"Domande e guide →","introTitle":"Fatto per Pakistan e Asia meridionale"},
"nl":{"navTools":"Alle tools","navCurrency":"Valuta","navAssistant":"Assistent","heroTitle":'GetTool — {n} <span class="hl">gratis tools</span> op één plek.',"heroLead":"Gratis tools zonder account: valuta, rekenmachines, PDF, foto's en tekst — in je browser, bestanden worden nooit geüpload.","searchPh":"Zoek een tool…","searchBtn":"Zoeken","statTools":"Gratis tools","statCurrencies":"Valuta's","statLanguages":"Talen","convTitle":"Valutaomrekenaar","convAmount":"Bedrag","convFrom":"Van","convTo":"Naar","allTools":"Alle gratis tools ({n})","allToolsSub":"Kies een categorie of zoek hierboven.","empty":"Geen tool gevonden. Probeer een ander woord.","catsTitle":"Blader per categorie","catsSub":"Tik op een categorie om tools te zien.","catTools":"{n} tools","topTitle":"Populaire tools","browseAll":"Bekijk alle {n} tools","copyResult":"Resultaat kopiëren","resultPh":"Je resultaat verschijnt hier…","copied":"Gekopieerd ✓","close":"Sluiten","toolsInCat":"{cat}-tools:","all":"Alles","countTools":"{n} tools gevonden","faqLink":"Vragen & gidsen →","introTitle":"Gemaakt voor Pakistan & Zuid-Azië"},
"pl":{"navTools":"Wszystkie narzędzia","navCurrency":"Waluty","navAssistant":"Asystent","heroTitle":'GetTool — {n} <span class="hl">darmowych narzędzi</span> w jednym miejscu.',"heroLead":"Darmowe narzędzia bez rejestracji: waluty, kalkulatory, PDF, zdjęcia i tekst — w przeglądarce, pliki nigdy nie są wysyłane.","searchPh":"Szukaj narzędzia…","searchBtn":"Szukaj","statTools":"Darmowych narzędzi","statCurrencies":"Walut","statLanguages":"Języków","convTitle":"Przelicznik walut","convAmount":"Kwota","convFrom":"Z","convTo":"Na","allTools":"Wszystkie darmowe narzędzia ({n})","allToolsSub":"Wybierz kategorię lub szukaj powyżej.","empty":"Nie znaleziono narzędzia. Spróbuj innego słowa.","catsTitle":"Przeglądaj kategorie","catsSub":"Dotknij kategorii, aby zobaczyć narzędzia.","catTools":"{n} narzędzi","topTitle":"Popularne narzędzia","browseAll":"Zobacz wszystkie {n} narzędzi","copyResult":"Kopiuj wynik","resultPh":"Wynik pojawi się tutaj…","copied":"Skopiowano ✓","close":"Zamknij","toolsInCat":"Narzędzia {cat}:","all":"Wszystkie","countTools":"Znaleziono {n} narzędzi","faqLink":"Pytania i poradniki →","introTitle":"Stworzone dla Pakistanu i Azji Południowej"},
"id":{"navTools":"Semua Alat","navCurrency":"Mata Uang","navAssistant":"Asisten","heroTitle":'GetTool — {n} <span class="hl">alat gratis</span> dalam satu tempat.',"heroLead":"Alat gratis tanpa daftar: mata uang, kalkulator, PDF, foto, dan teks — berjalan di browser, file tidak pernah diunggah.","searchPh":"Cari alat…","searchBtn":"Cari","statTools":"Alat gratis","statCurrencies":"Mata uang","statLanguages":"Bahasa","convTitle":"Konverter Mata Uang","convAmount":"Jumlah","convFrom":"Dari","convTo":"Ke","allTools":"Semua alat gratis ({n})","allToolsSub":"Pilih kategori atau cari di atas.","empty":"Alat tidak ditemukan. Coba kata lain.","catsTitle":"Jelajahi kategori","catsSub":"Ketuk kategori untuk melihat alatnya.","catTools":"{n} alat","topTitle":"Alat populer","browseAll":"Lihat semua {n} alat","copyResult":"Salin hasil","resultPh":"Hasil akan muncul di sini…","copied":"Disalin ✓","close":"Tutup","toolsInCat":"Alat {cat}:","all":"Semua","countTools":"{n} alat ditemukan","faqLink":"Pertanyaan & panduan →","introTitle":"Dibuat untuk Pakistan & Asia Selatan"},
"ms":{"navTools":"Semua Alat","navCurrency":"Mata Wang","navAssistant":"Pembantu","heroTitle":'GetTool — {n} <span class="hl">alat percuma</span> dalam satu tempat.',"heroLead":"Alat percuma tanpa daftar: mata wang, kalkulator, PDF, foto dan teks — berjalan dalam pelayar, fail tidak pernah dimuat naik.","searchPh":"Cari alat…","searchBtn":"Cari","statTools":"Alat percuma","statCurrencies":"Mata wang","statLanguages":"Bahasa","convTitle":"Penukar Mata Wang","convAmount":"Jumlah","convFrom":"Dari","convTo":"Ke","allTools":"Semua alat percuma ({n})","allToolsSub":"Pilih kategori atau cari di atas.","empty":"Alat tidak dijumpai. Cuba perkataan lain.","catsTitle":"Layari kategori","catsSub":"Ketik kategori untuk melihat alat.","catTools":"{n} alat","topTitle":"Alat popular","browseAll":"Lihat semua {n} alat","copyResult":"Salin hasil","resultPh":"Hasil akan muncul di sini…","copied":"Disalin ✓","close":"Tutup","toolsInCat":"Alat {cat}:","all":"Semua","countTools":"{n} alat dijumpai","faqLink":"Soalan & panduan →","introTitle":"Dibuat untuk Pakistan & Asia Selatan"},
"bn":{"navTools":"সব টুল","navCurrency":"মুদ্রা","navAssistant":"সহকারী","heroTitle":'GetTool — {n}টি <span class="hl">ফ্রি টুল</span> এক জায়গায়।',"heroLead":"সাইন আপ ছাড়া ফ্রি টুল: মুদ্রা, ক্যালকুলেটর, PDF, ছবি ও টেক্সট — ব্রাউজারে চলে, ফাইল কখনো আপলোড হয় না।","searchPh":"টুল খুঁজুন…","searchBtn":"খুঁজুন","statTools":"ফ্রি টুল","statCurrencies":"মুদ্রা","statLanguages":"ভাষা","convTitle":"মুদ্রা রূপান্তরকারী","convAmount":"পরিমাণ","convFrom":"থেকে","convTo":"তে","allTools":"সব ফ্রি টুল ({n})","allToolsSub":"বিভাগ বেছে নিন বা উপরে খুঁজুন।","empty":"কোনো টুল পাওয়া যায়নি। অন্য শব্দ চেষ্টা করুন।","catsTitle":"বিভাগ অনুযায়ী","catsSub":"টুল দেখতে বিভাগে ট্যাপ করুন।","catTools":"{n}টি টুল","topTitle":"জনপ্রিয় টুল","browseAll":"সব {n}টি টুল দেখুন","copyResult":"ফলাফল কপি করুন","resultPh":"ফলাফল এখানে দেখা যাবে…","copied":"কপি হয়েছে ✓","close":"বন্ধ করুন","toolsInCat":"{cat} টুল:","all":"সব","countTools":"{n}টি টুল পাওয়া গেছে","faqLink":"প্রশ্ন ও গাইড →","introTitle":"পাকিস্তান ও দক্ষিণ এশিয়ার জন্য তৈরি"},
"vi":{"navTools":"Tất cả công cụ","navCurrency":"Tiền tệ","navAssistant":"Trợ lý","heroTitle":'GetTool — {n} <span class="hl">công cụ miễn phí</span> tại một nơi.',"heroLead":"Công cụ miễn phí không cần đăng ký: tiền tệ, máy tính, PDF, ảnh và văn bản — chạy trong trình duyệt, tệp không bao giờ bị tải lên.","searchPh":"Tìm công cụ…","searchBtn":"Tìm","statTools":"Công cụ miễn phí","statCurrencies":"Tiền tệ","statLanguages":"Ngôn ngữ","convTitle":"Chuyển đổi tiền tệ","convAmount":"Số tiền","convFrom":"Từ","convTo":"Sang","allTools":"Tất cả công cụ miễn phí ({n})","allToolsSub":"Chọn danh mục hoặc tìm ở trên.","empty":"Không tìm thấy công cụ. Thử từ khác.","catsTitle":"Duyệt theo danh mục","catsSub":"Chạm vào danh mục để xem công cụ.","catTools":"{n} công cụ","topTitle":"Công cụ nổi bật","browseAll":"Xem tất cả {n} công cụ","copyResult":"Sao chép kết quả","resultPh":"Kết quả sẽ hiện ở đây…","copied":"Đã sao chép ✓","close":"Đóng","toolsInCat":"Công cụ {cat}:","all":"Tất cả","countTools":"Tìm thấy {n} công cụ","faqLink":"Câu hỏi & hướng dẫn →","introTitle":"Làm cho Pakistan & Nam Á"},
}
CATS_I18N = {  # cat -> {lang: name}
 "Paisay":{"ar":"المال","es":"Dinero","zh":"金钱","fr":"Argent","de":"Geld","pt":"Dinheiro","ru":"Деньги","tr":"Para","ja":"お金","ko":"돈","it":"Denaro","nl":"Geld","pl":"Pieniądze","id":"Uang","ms":"Wang","bn":"টাকা","vi":"Tiền"},
 "Calculator":{"ar":"حاسبة","es":"Calculadora","zh":"计算器","fr":"Calculatrice","de":"Rechner","pt":"Calculadora","ru":"Калькулятор","tr":"Hesaplayıcı","ja":"計算機","ko":"계산기","it":"Calcolatrice","nl":"Rekenmachine","pl":"Kalkulator","id":"Kalkulator","ms":"Kalkulator","bn":"ক্যালকুলেটর","vi":"Máy tính"},
 "Text":{"ar":"النص","es":"Texto","zh":"文本","fr":"Texte","de":"Text","pt":"Texto","ru":"Текст","tr":"Metin","ja":"テキスト","ko":"텍스트","it":"Testo","nl":"Tekst","pl":"Tekst","id":"Teks","ms":"Teks","bn":"টেক্সট","vi":"Văn bản"},
 "Date & Time":{"ar":"التاريخ والوقت","es":"Fecha y hora","zh":"日期与时间","fr":"Date et heure","de":"Datum & Zeit","pt":"Data e hora","ru":"Дата и время","tr":"Tarih ve Saat","ja":"日付と時刻","ko":"날짜와 시간","it":"Data e ora","nl":"Datum & tijd","pl":"Data i czas","id":"Tanggal & Waktu","ms":"Tarikh & Masa","bn":"তারিখ ও সময়","vi":"Ngày & giờ"},
 "Converter":{"ar":"المحول","es":"Conversor","zh":"转换器","fr":"Convertisseur","de":"Umrechner","pt":"Conversor","ru":"Конвертер","tr":"Dönüştürücü","ja":"コンバーター","ko":"변환기","it":"Convertitore","nl":"Omrekenaar","pl":"Przelicznik","id":"Konverter","ms":"Penukar","bn":"রূপান্তরকারী","vi":"Chuyển đổi"},
 "Sehat":{"ar":"الصحة","es":"Salud","zh":"健康","fr":"Santé","de":"Gesundheit","pt":"Saúde","ru":"Здоровье","tr":"Sağlık","ja":"健康","ko":"건강","it":"Salute","nl":"Gezondheid","pl":"Zdrowie","id":"Kesehatan","ms":"Kesihatan","bn":"স্বাস্থ্য","vi":"Sức khỏe"},
 "Developer":{"ar":"المطور","es":"Desarrollador","zh":"开发者","fr":"Développeur","de":"Entwickler","pt":"Desenvolvedor","ru":"Разработка","tr":"Geliştirici","ja":"開発者","ko":"개발자","it":"Sviluppatore","nl":"Ontwikkelaar","pl":"Programista","id":"Pengembang","ms":"Pembangun","bn":"ডেভেলপার","vi":"Nhà phát triển"},
 "Photo & Video":{"ar":"الصور والفيديو","es":"Foto y video","zh":"照片与视频","fr":"Photo et vidéo","de":"Foto & Video","pt":"Foto e vídeo","ru":"Фото и видео","tr":"Fotoğraf ve Video","ja":"写真と動画","ko":"사진과 동영상","it":"Foto e video","nl":"Foto & video","pl":"Zdjęcia i wideo","id":"Foto & Video","ms":"Foto & Video","bn":"ছবি ও ভিডিও","vi":"Ảnh & video"},
 "Gaming":{"ar":"الألعاب","es":"Juegos","zh":"游戏","fr":"Jeux","de":"Gaming","pt":"Jogos","ru":"Игры","tr":"Oyun","ja":"ゲーム","ko":"게임","it":"Giochi","nl":"Gaming","pl":"Gry","id":"Game","ms":"Permainan","bn":"গেমিং","vi":"Trò chơi"},
 "Rozana":{"ar":"اليومي","es":"Diario","zh":"日常","fr":"Quotidien","de":"Alltag","pt":"Diário","ru":"Ежедневно","tr":"Günlük","ja":"日常","ko":"일상","it":"Quotidiano","nl":"Dagelijks","pl":"Codzienne","id":"Harian","ms":"Harian","bn":"দৈনন্দিন","vi":"Hằng ngày"},
 "Fun":{"ar":"المرح","es":"Diversión","zh":"趣味","fr":"Amusement","de":"Spaß","pt":"Diversão","ru":"Развлечения","tr":"Eğlence","ja":"楽しみ","ko":"재미","it":"Divertimento","nl":"Plezier","pl":"Zabawa","id":"Hiburan","ms":"Hiburan","bn":"মজা","vi":"Giải trí"},
}
GUIDE_I18N = {lang: {"does": d, "how": h, "related": r, "next": n, "open": o} for lang, d, h, r, n, o in [
 ("ar","ماذا تفعل هذه الأداة","طريقة الاستخدام","أدوات مجانية ذات صلة","الخطوة التالية","فتح الأداة ←"),
 ("es","Qué hace esta herramienta","Cómo usarla","Herramientas gratis relacionadas","Siguiente paso","Abrir herramienta →"),
 ("zh","此工具的作用","使用方法","相关免费工具","下一步","打开工具 →"),
 ("fr","À quoi sert cet outil","Comment l'utiliser","Outils gratuits liés","Étape suivante","Ouvrir l'outil →"),
 ("de","Was dieses Tool macht","So geht's","Ähnliche kostenlose Tools","Nächster Schritt","Tool öffnen →"),
 ("pt","O que esta ferramenta faz","Como usar","Ferramentas grátis relacionadas","Próximo passo","Abrir ferramenta →"),
 ("ru","Что делает инструмент","Как пользоваться","Похожие бесплатные инструменты","Следующий шаг","Открыть инструмент →"),
 ("tr","Bu araç ne yapar","Nasıl kullanılır","İlgili ücretsiz araçlar","Sonraki adım","Aracı aç →"),
 ("ja","このツールの機能","使い方","関連する無料ツール","次のステップ","ツールを開く →"),
 ("ko","이 도구가 하는 일","사용 방법","관련 무료 도구","다음 단계","도구 열기 →"),
 ("it","Cosa fa questo strumento","Come usarlo","Strumenti gratuiti correlati","Passo successivo","Apri strumento →"),
 ("nl","Wat deze tool doet","Zo gebruik je het","Gerelateerde gratis tools","Volgende stap","Tool openen →"),
 ("pl","Co robi to narzędzie","Jak używać","Powiązane darmowe narzędzia","Następny krok","Otwórz narzędzie →"),
 ("id","Fungsi alat ini","Cara menggunakan","Alat gratis terkait","Langkah berikutnya","Buka alat →"),
 ("ms","Fungsi alat ini","Cara menggunakan","Alat percuma berkaitan","Langkah seterusnya","Buka alat →"),
 ("bn","এই টুল যা করে","কীভাবে ব্যবহার করবেন","সম্পর্কিত ফ্রি টুল","পরবর্তী ধাপ","টুল খুলুন →"),
 ("vi","Công cụ này làm gì","Cách sử dụng","Công cụ miễn phí liên quan","Bước tiếp theo","Mở công cụ →"),
]}

OLD_N, NEW_N = 162, 162 + len(TOOLS)
CAT_EN = {"Paisay":"Money","Sehat":"Health","Rozana":"Daily"}
CAT_COLOR = {"Paisay":"#047857","Calculator":"#2563eb","Text":"#7c3aed","Date & Time":"#b45309",
 "Converter":"#0e7490","Sehat":"#be123c","Developer":"#4338ca","Photo & Video":"#be185d",
 "Gaming":"#15803d","Rozana":"#0f766e","Fun":"#c2410c"}

def esc(x): return html.escape(x, quote=True)
def must(old, new, count=1):
    global s
    assert old in s, "NOT FOUND: " + old[:90]
    s = s.replace(old, new, count)

# ---------- counts 162 -> NEW_N (targeted phrases only) ----------
for a, b in [
 ("GetTool: 162 free online tools", f"GetTool: {NEW_N} free online tools"),
 ("GetTool keeps 162 free tools", f"GetTool keeps {NEW_N} free tools"),
 ("GetTool — 162 Free Online Tools", f"GetTool — {NEW_N} Free Online Tools"),
 ('"slogan": "162 free online tools', f'"slogan": "{NEW_N} free online tools'),
 ("GetTool builds 162 free online tools", f"GetTool builds {NEW_N} free online tools"),
 ("website with 162 tools", f"website with {NEW_N} tools"),
 ('"name": "All 162 free online tools', f'"name": "All {NEW_N} free online tools'),
 ('"numberOfItems": 162', f'"numberOfItems": {NEW_N}'),
 ("GetTool — 162 <span", f"GetTool — {NEW_N} <span"),
 ('<b id="statTools">162</b>', f'<b id="statTools">{NEW_N}</b>'),
 ("<h2>GetTool — 162 free online tools</h2>", f"<h2>GetTool — {NEW_N} free online tools</h2>"),
 ("Browse all 162 tools", f"Browse all {NEW_N} tools"),
 ("All 162 Free Online Tools", f"All {NEW_N} Free Online Tools"),
 ("All (162)", f"All ({NEW_N})"),
 ('<p class="count-line" id="countLine">162 tools found</p>',
  f'<p class="count-line" id="countLine">{NEW_N} tools found</p>'),
 ("All 162 tools —", f"All {NEW_N} tools —"),
 ("puts 162 tools together", f"puts {NEW_N} tools together"),
 ("All 162 GetTool tools", f"All {NEW_N} GetTool tools"),
 ("collection of 162 everyday", f"collection of {NEW_N} everyday"),
 ('<span id="footCount">162</span>', f'<span id="footCount">{NEW_N}</span>'),
]:
    if a in s: s = s.replace(a, b)
# language claims
s = s.replace('"availableLanguage": ["en", "hi", "ur"]',
              '"availableLanguage": ["en", "hi", "ar", "es", "zh", "fr", "de"]')
s = s.replace('"inLanguage": ["en", "hi", "ur"]', '"inLanguage": ["en", "hi", "ar", "es", "zh", "fr", "de"]')
s = s.replace('"inLanguage":["en","hi","ur"]', '"inLanguage":["en","hi","ar","es","zh","fr","de"]')
s = s.replace('"Available in English, Hindi, Roman Urdu and Urdu"',
              '"Available in 20 languages including English, Roman Urdu, Hindi, Arabic, Spanish and Chinese"')
s = s.replace("in English, Hindi, Roman Urdu and Urdu. No signup, no cost.",
              "in 20 languages including English, Roman Urdu, Hindi, Arabic, Spanish and Chinese. No signup, no cost.")
s = s.replace("and speaks English, Hindi, Roman Urdu and Urdu.",
              "and speaks 20 languages including English, Roman Urdu, Hindi, Arabic, Spanish and Chinese.")
s = s.replace('GetTool is available in English, Hindi, Roman Urdu and Urdu. Use the language selector at the top of the page to switch — tool names, descriptions and buttons change to your language.', 'GetTool is available in 20 languages including English, Roman Urdu, Hindi, Arabic, Spanish, Chinese, French and German. Use the language selector at the top of the page to switch — the interface changes to your language, and tool guides stay in English.')
must('<div><b>4</b><span data-i18n="statLanguages">Languages</span></div>',
     '<div><b>20</b><span data-i18n="statLanguages">Languages</span></div>')

# ItemList: append new tools after position 162 entry (Ramadan, last item)
items = []
for i, t in enumerate(TOOLS):
    items.append('        {"@type": "ListItem", "position": %d, "name": %s, "url": "https://gettool.online/%s", "description": %s}'
                 % (OLD_N + 1 + i, json.dumps(t[1]), t[0], json.dumps(t[5])))
m = re.search(r'(\{"@type": "ListItem", "position": 162, "name": "Ramadan Timetable[^\n]*\n)', s)
assert m, "ItemList tail not found"
s = s[:m.end()-1] + ",\n" + ",\n".join(items) + "\n" + s[m.end():]

# ---------- theme: early script + CSS + toggle button ----------
must('<meta name="color-scheme" content="light dark" />',
 '<meta name="color-scheme" content="light dark" />\n'
 '<script>/* GT_UPGRADE_20261221 theme: saved choice wins, else system */\n'
 'try{var gtT=localStorage.getItem("gettool-theme");'
 'if(gtT!=="dark"&&gtT!=="light")gtT=window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";'
 'document.documentElement.dataset.theme=gtT;}catch(e){}</script>')
must("""  @media (prefers-color-scheme: dark){
    :root{ --bg:#0a130e; --surface:#122019; --surface2:#0e1a13; --ink:#e9f4ec; --muted:#9db8a7;
      --brand:#2fbf8f; --brand-dark:#0a2e22; --brand-soft:#173528; --accent:#fbbf24; --accent-ink:#fde68a;
      --line:#243a2d; --danger:#f97066; --shadow:0 10px 30px rgba(0,0,0,.35); }
  }""",
"""  @media (prefers-color-scheme: dark){
    :root{ --bg:#0a130e; --surface:#122019; --surface2:#0e1a13; --ink:#e9f4ec; --muted:#9db8a7;
      --brand:#2fbf8f; --brand-dark:#0a2e22; --brand-soft:#173528; --accent:#fbbf24; --accent-ink:#fde68a;
      --line:#243a2d; --danger:#f97066; --shadow:0 10px 30px rgba(0,0,0,.35); }
  }
  /* Manual theme toggle overrides the system preference both ways */
  html[data-theme="dark"]{color-scheme:dark;--bg:#0a130e;--surface:#122019;--surface2:#0e1a13;--ink:#e9f4ec;--muted:#9db8a7;
    --brand:#2fbf8f;--brand-dark:#0a2e22;--brand-soft:#173528;--accent:#fbbf24;--accent-ink:#fde68a;
    --line:#243a2d;--danger:#f97066;--shadow:0 10px 30px rgba(0,0,0,.35)}
  html[data-theme="light"]{color-scheme:light;--bg:#edf3ef;--surface:#ffffff;--surface2:#f4f8f5;--ink:#0e2018;--muted:#40594a;
    --brand:#047857;--brand-dark:#053f31;--brand-soft:#d9efe3;--accent:#f59e0b;--accent-ink:#7c4a03;
    --line:#d5e2d9;--danger:#b42318;--shadow:0 10px 30px rgba(5,63,49,.10)}
  html[data-theme="dark"] .swap{color:var(--brand)}
  html[data-theme="dark"] .tn-chips button[aria-pressed="true"]{color:#06231a}
  html[data-theme="dark"] .msg-actions button{color:var(--brand)}
  .theme-toggle{font-size:1.05rem;line-height:1}
  /* Smart search suggestions */
  .search-wrap{position:relative;max-width:520px}
  .search-wrap .searchbox{max-width:none}
  .suggest{position:absolute;left:0;right:0;top:calc(100% + 6px);background:var(--surface);color:var(--ink);
    border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);overflow:hidden;z-index:60;text-align:left}
  .suggest[hidden]{display:none}
  .suggest button{display:flex;gap:10px;align-items:center;width:100%;text-align:left;background:none;border:0;
    padding:11px 14px;color:var(--ink);min-height:48px}
  .suggest button .sym{width:34px;height:34px;border-radius:9px;background:var(--brand-soft);color:var(--brand);
    display:grid;place-items:center;font-weight:800;font-size:.8rem;flex:none}
  .suggest button b{display:block;font-size:.92rem}
  .suggest button span.d{display:block;color:var(--muted);font-size:.8rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:340px}
  .suggest button.active,.suggest button:hover{background:var(--surface2)}
  .suggest .sug-head{padding:9px 14px 3px;font-size:.72rem;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
  .next-step{border:1.5px solid var(--brand);background:var(--brand-soft);border-radius:14px;padding:14px 16px;margin:16px 0}
  .next-step h3{margin:0 0 6px}
  .next-step a{font-weight:800}""")

# language selector: 20 options, Urdu-script option removed, theme toggle added
opts = "\n".join(f'        <option value="{c}">{esc(n)}</option>' for c, n in LANGS)
must("""      <select class="lang-select" id="langSelect" aria-label="Language / زبان / भाषा">
        <option value="en">English</option>
        <option value="hi">हिन्दी</option>
        <option value="roman">Roman Urdu</option>
        <option value="ur">اردو</option>
      </select>""",
 f"""      <button type="button" class="theme-toggle" id="themeToggle" aria-label="Dark / light theme" title="Dark / light">☾</button>
      <select class="lang-select" id="langSelect" aria-label="Language">
{opts}
      </select>""")

# search suggestions container
must("""      <form class="searchbox" id="heroSearch">
        <input id="heroQ" type="search" placeholder="Search a tool… e.g. clipper" aria-label="Search a tool" autocomplete="off">
        <button type="submit" id="heroSearchBtn">Search</button>
      </form>""",
"""      <div class="search-wrap">
      <form class="searchbox" id="heroSearch">
        <input id="heroQ" type="search" placeholder="Search a tool… e.g. clipper (Ctrl+K)" aria-label="Search a tool" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="suggestBox">
        <button type="submit" id="heroSearchBtn">Search</button>
      </form>
      <div class="suggest" id="suggestBox" role="listbox" hidden></div>
      </div>""")

# ---------- static grid cards + guide cards (prerender source of truth) ----------
cards = []
for t in TOOLS:
    tid, name, cat, sym, desc_r, desc_en = t[0], t[1], t[2], t[3], t[4], t[5]
    cards.append(f'''    <a class="card" href="/{tid}" data-tool="{tid}">
      <span class="sym" style="--c:{CAT_COLOR[cat]}">{esc(sym)}</span>
      <h3>{esc(name)}</h3><p>{esc(desc_en)}</p>
      <span class="cat">{esc(CAT_EN.get(cat, cat))}</span>
    </a>''')
must('    </div>\n    <div class="empty" id="empty"',
     "\n".join(cards) + '\n    </div>\n    <div class="empty" id="empty"')

from collections import Counter
new_by_cat = Counter(t[2] for t in TOOLS)
# static chips + guide counts
for cat, add in new_by_cat.items():
    en = CAT_EN.get(cat, cat)
    m = re.search(r'(data-cat="' + re.escape(html.escape(cat, quote=True)) + r'" aria-pressed="false">[^<]*\()(\d+)(\))', s)
    if m:
        s = s[:m.start(2)] + str(int(m.group(2)) + add) + s[m.end(2):]
    m = re.search(r'(<summary><h3>' + re.escape(html.escape(en)) + r' tools</h3><span class="gcount">)(\d+)( free tools</span>)', s)
    if m:
        s = s[:m.start(2)] + str(int(m.group(2)) + add) + s[m.end(2):]

# guide cards into each category's guide-grid (before its closing </div></details>)
for t in TOOLS:
    tid, name, cat, guide, steps = t[0], t[1], t[2], t[10], t[11]
    en = CAT_EN.get(cat, cat)
    card = (f'<article class="guide-card" id="guide-{tid}">\n'
            f'          <h4><a href="/{tid}" data-open="{tid}">{esc(name)}</a></h4>\n'
            f'          <p>{esc(guide)}</p>\n'
            f'          <p class="ghow">How to use it</p>\n'
            f'          <ol class="guide-steps">' + "".join(f"<li>{esc(x)}</li>" for x in steps.split("|")) + '</ol>\n'
            f'          <div class="guide-open"><a href="/{tid}" data-open="{tid}">Open the free {esc(name.split(" — ")[0])} →</a></div>\n'
            f'        </article>')
    pat = re.compile(r'(<summary><h3>' + re.escape(html.escape(en)) + r' tools</h3>.*?<div class="guide-grid">)(.*?)(</div>\s*</details>)', re.S)
    m = pat.search(s)
    assert m, "guide grid not found: " + en
    s = s[:m.end(2)] + card + s[m.end(2):]

# ---------- sheetGuideHtml: next-step box ----------
must("""  return `<div class="guide-box">
    <h3>${esc(L.does)}</h3>""",
"""  const nextTool=(typeof GT_NEXT!=="undefined"&&GT_NEXT[tool.id])?TOOLS.find(x=>x.id===GT_NEXT[tool.id]):related[0];
  return `<div class="guide-box">
    ${nextTool?`<div class="next-step"><h3>${esc(L.next||"Next step")}</h3><a href="${toolHref(nextTool.id)}" data-open="${nextTool.id}">${esc(nextTool.name)} →</a><p>${esc(toolDesc(nextTool))}</p></div>`:""}
    <h3>${esc(L.does)}</h3>""")

# ---------- renderGrid: synonym/token search ----------
must('    return (tool.name+" "+tool.desc+" "+toolDesc(tool)+" "+tool.cat+" "+catName(tool.cat)+" "+tool.id.replace(/-/g," ")).toLowerCase().includes(q);',
     '    return gtMatch(tool,q);')

# assistant: urdu command -> roman (Urdu-script UI removed)
s = s.replace('["ur",/(urdu script|اردو)/]', '["roman",/(urdu script|اردو)/]')
s = s.replace('const names={en:"English",hi:"हिन्दी",roman:"Roman Urdu",ur:"اردو"};',
              'const names={en:"English",hi:"हिन्दी",roman:"Roman Urdu"};')

# ---------- JS upgrade block ----------
def js_field(f):
    if f[0] == "n": return f'n({json.dumps(f[1])},{json.dumps(f[2])},{json.dumps(f[3])})'
    if f[0] == "t": return f't({json.dumps(f[1])},{json.dumps(f[2])},{json.dumps(f[3])})'
    if f[0] == "ta": return f'ta({json.dumps(f[1])},{json.dumps(f[2])},{json.dumps(f[3])})'
    if f[0] == "s": return f's({json.dumps(f[1])},{json.dumps(f[2])},{json.dumps(f[3])},{json.dumps(f[4])})'
    raise ValueError(f)

tool_calls, desc_assign, guide_assign, title_assign, next_map = [], {}, {}, {}, {}
for t in TOOLS:
    tid, name, cat, sym, desc_r, desc_en, fields, run, related, nxt, guide, steps = t
    tool_calls.append(
        f'tool({json.dumps(tid)},{json.dumps(name)},{json.dumps(desc_r)},{json.dumps(cat)},{json.dumps(sym)},'
        f'[{",".join(js_field(f) for f in fields)}],{run},'
        f'{{updated:"21 December 2026",related:{json.dumps(related)}}});')
    desc_assign[tid] = [desc_en, desc_en]  # en, hi fallback slot (toolDesc overridden below)
    guide_assign[tid] = [guide, steps]
    title_assign[tid] = name
    next_map[tid] = nxt
# workflow next-step chains for existing tools (JellyKit pipeline idea, own mapping)
next_map.update({
 "image-compressor":"image-resizer","image-resizer":"image-to-pdf","image-to-pdf":"pdf-merge",
 "pdf-merge":"pdf-compress","pdf-split":"pdf-compress","passport-photo-maker":"image-to-pdf",
 "video-clipper":"youtube-transcript","youtube-transcript":"word-counter","word-counter":"keyword-density",
 "usd-pkr":"currency-converter","currency-converter":"percentage","zakat":"gold",
 "pakistan-income-tax":"salary","salary":"mortgage-calculator","loan-emi":"mortgage-calculator",
 "cv-maker":"cover-letter","qr-generator":"whatsapp-link-generator","password-generator":"password-strength-checker",
 "json-formatter":"json-diff","pubg-sensitivity":"dpi-calculator","hashtag-generator":"instagram-caption",
 "caption-formatter":"hashtag-generator","bmi-calculator":"calorie","prayer-times":"ramadan-timetable",
})

js_block = r"""
/* ================= GT_UPGRADE_20261221 =================
   Theme toggle, smart search suggestions, next-tool workflow steps,
   20 languages (Urdu-script option removed, Roman Urdu kept), 26 new tools.
   Inspired by competitor feature patterns; all code written for GetTool. */
const GT_NEXT = __NEXT__;
const GT_LANGS = __LANG_CODES__;
Object.assign(LANG_LOCALE, __LOCALES__);
__UI_ASSIGN__
__CAT_ASSIGN__
__GUIDE_ASSIGN__
GUIDE_LABELS.en.next="Next step"; GUIDE_LABELS.hi.next="अगला कदम"; GUIDE_LABELS.roman.next="Agla step";
/* Tool descriptions: en/hi keep theirs, roman keeps original, every other
   language uses the English description (never Urdu script). */
toolDesc = function(tool){
  if(LANG==="roman")return tool.desc;
  const d=DESC_I18N[tool.id];
  if(!d)return tool.desc;
  return LANG==="hi"&&d[1]?d[1]:d[0];
};
const gtApplyOrig = applyLanguage;
applyLanguage = function(lang){
  if(!GT_LANGS.includes(lang))lang="en";
  if(["en","hi","roman"].includes(lang)){ gtApplyOrig(lang); }
  else{
    LANG=lang;
    document.documentElement.lang=lang;
    document.documentElement.dir=(lang==="ar")?"rtl":"ltr";
    document.body.dataset.lang=lang;
    $("#langSelect").value=lang;
    $$("[data-i18n]").forEach(el=>{el.textContent=tUI(el.dataset.i18n,{n:TOOLS.length,c:CURRENCIES.length});});
    $("#heroTitle").innerHTML=tUI("heroTitle",{n:TOOLS.length,c:CURRENCIES.length});
    $("#heroLead").textContent=tUI("heroLead");
    $("#heroQ").placeholder=tUI("searchPh");
    $("#heroQ").setAttribute("aria-label",tUI("searchPh"));
    $("#heroSearchBtn").textContent=tUI("searchBtn");
    fxRenderNote();
    $("#empty").textContent=tUI("empty");
    const faqQ=$("#faqSearch");if(faqQ)faqQ.placeholder=tUI("faqPh");
    renderChips();renderGrid();renderCategories();renderTop();renderFavourites();renderRecent();convUpdate();renderAsstQuick();
    if(currentCategory&&typeof showCategory==="function")showCategory(currentCategory,true);
    if(currentTool)openTool(currentTool.id);
  }
  try{localStorage.setItem("gettool-lang",LANG);}catch(e){}
  gtSyncThemeBtn();
};
/* theme toggle */
function gtSyncThemeBtn(){
  const b=$("#themeToggle");if(!b)return;
  const dark=document.documentElement.dataset.theme==="dark";
  b.textContent=dark?"☀":"☾";
  b.setAttribute("aria-label",dark?"Switch to light theme":"Switch to dark theme");
  b.setAttribute("aria-pressed",dark?"true":"false");
}
(function(){
  const b=$("#themeToggle");if(!b)return;
  gtSyncThemeBtn();
  b.addEventListener("click",()=>{
    const next=document.documentElement.dataset.theme==="dark"?"light":"dark";
    document.documentElement.dataset.theme=next;
    try{localStorage.setItem("gettool-theme",next);}catch(e){}
    gtSyncThemeBtn();
  });
})();
/* smart search: synonyms + token + fuzzy scoring */
const GT_SYN={merge:["join","combine","pdf"],join:["merge","combine"],combine:["merge","join"],
 shrink:["compress","smaller"],compress:["shrink","smaller","kb"],photo:["image","picture","pic"],
 image:["photo","picture"],pic:["photo","image"],dollar:["usd","pkr"],salary:["tankhwah","pay","income"],
 namaz:["prayer","salah"],prayer:["namaz"],pass:["password"],password:["pass","login"],
 video:["clip","reel","shorts"],clip:["video","clipper"],age:["umar","birthday"],umar:["age"],
 tax:["fbr","salary","gst"],gold:["sona","tola"],sona:["gold"],loan:["qist","emi","mortgage"],
 qist:["loan","emi"],name:["username","stylish"],caption:["hashtag","instagram"],
 invoice:["bill","receipt"],bill:["invoice","split"],sleep:["neend","wake"],neend:["sleep"],
 protein:["diet","muscle"],title:["youtube","heading"],cron:["schedule","job"],
 contrast:["colour","color","readable"],color:["colour","palette"],colour:["color","palette"]};
function gtHay(tool){
  return (tool.name+" "+tool.desc+" "+toolDesc(tool)+" "+tool.cat+" "+catName(tool.cat)+" "+tool.id.replace(/-/g," ")).toLowerCase();
}
function gtScore(tool,q){
  const hay=gtHay(tool),name=tool.name.toLowerCase();
  let score=0;
  for(const tok of q.split(/\s+/).filter(Boolean)){
    const alts=[tok].concat(GT_SYN[tok]||[]);
    let best=0;
    for(const a of alts){
      if(name.startsWith(a))best=Math.max(best,50);
      else if(name.includes(a))best=Math.max(best,35);
      else if(tool.id.replace(/-/g," ").includes(a))best=Math.max(best,25);
      else if(hay.includes(a))best=Math.max(best,12);
    }
    if(!best){ /* fuzzy subsequence on the name, e.g. "compres imag" */
      let i=0;for(const ch of name){if(ch===tok[i])i++;if(i===tok.length)break;}
      if(i===tok.length)best=6;
    }
    if(!best)return 0;
    score+=best;
  }
  return score;
}
function gtMatch(tool,q){ return !q||gtScore(tool,q)>0; }
(function(){
  const input=$("#heroQ"),box=$("#suggestBox");
  if(!input||!box)return;
  let items=[],active=-1;
  const POPULAR=["video-clipper","usd-pkr","pakistan-income-tax","pdf-merge","passport-photo-maker","pubg-sensitivity","qr-generator","image-compressor"];
  function render(list,head){
    items=list;active=-1;
    if(!list.length){box.hidden=true;input.setAttribute("aria-expanded","false");return;}
    box.innerHTML=(head?'<div class="sug-head">'+esc(head)+"</div>":"")+
      list.map((tool,i)=>'<button type="button" role="option" data-sug="'+tool.id+'" id="sug-'+i+'">'+
        '<span class="sym">'+esc(tool.sym)+'</span><span><b>'+esc(tool.name)+'</b>'+
        '<span class="d">'+esc(toolDesc(tool))+'</span></span></button>').join("");
    box.hidden=false;input.setAttribute("aria-expanded","true");
    box.querySelectorAll("[data-sug]").forEach(b=>b.addEventListener("mousedown",e=>{
      e.preventDefault();hide();pushToolUrl(b.dataset.sug);openTool(b.dataset.sug);
    }));
  }
  function hide(){box.hidden=true;input.setAttribute("aria-expanded","false");active=-1;}
  function update(){
    const q=input.value.trim().toLowerCase();
    if(!q){render(POPULAR.map(id=>TOOLS.find(x=>x.id===id)).filter(Boolean),"Popular tools");return;}
    const ranked=TOOLS.map(tool=>[gtScore(tool,q),tool]).filter(x=>x[0]>0)
      .sort((a,b)=>b[0]-a[0]).slice(0,7).map(x=>x[1]);
    render(ranked,"");
  }
  input.addEventListener("focus",update);
  input.addEventListener("input",update);
  input.addEventListener("blur",()=>setTimeout(hide,150));
  input.addEventListener("keydown",e=>{
    if(box.hidden)return;
    const btns=[...box.querySelectorAll("[data-sug]")];
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){
      e.preventDefault();
      active=e.key==="ArrowDown"?Math.min(active+1,btns.length-1):Math.max(active-1,0);
      btns.forEach((b,i)=>b.classList.toggle("active",i===active));
    }else if(e.key==="Enter"&&active>=0&&btns[active]){
      e.preventDefault();const id=btns[active].dataset.sug;hide();pushToolUrl(id);openTool(id);
    }else if(e.key==="Escape"){hide();}
  });
  document.addEventListener("keydown",e=>{
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){
      e.preventDefault();input.scrollIntoView({behavior:"smooth",block:"center"});input.focus();input.select();
    }
  });
})();
/* 26 new tools (21 Dec 2026 batch) */
__TOOL_CALLS__
Object.assign(DESC_I18N, __DESC_ASSIGN__);
Object.assign(TOOL_GUIDES, __GUIDE_ASSIGN2__);
Object.assign(TOOL_TITLES, __TITLE_ASSIGN__);
/* restore saved language (Urdu-script saved value falls back to Roman Urdu) */
(function(){
  let saved=null;try{saved=localStorage.getItem("gettool-lang");}catch(e){}
  if(saved==="ur")saved="roman";
  if(saved&&GT_LANGS.includes(saved)&&saved!=="en"){
    /* applied after the default applyLanguage("en") below via microtask */
    setTimeout(()=>applyLanguage(saved),0);
  }
})();
/* ================= /GT_UPGRADE_20261221 ================= */
"""
ui_assign = "\n".join(f"UI_STR[{json.dumps(k)}]={json.dumps(v, ensure_ascii=False)};" for k, v in UI.items())
cat_assign = "\n".join(
    f'CAT_I18N[{json.dumps(cat)}]=Object.assign(CAT_I18N[{json.dumps(cat)}]||{{}}, {json.dumps(names, ensure_ascii=False)});'
    for cat, names in CATS_I18N.items())
guide_assign_js = "\n".join(f"GUIDE_LABELS[{json.dumps(k)}]={json.dumps(v, ensure_ascii=False)};"
                            for k, v in GUIDE_I18N.items())
js_block = (js_block
    .replace("__NEXT__", json.dumps(next_map))
    .replace("__LANG_CODES__", json.dumps([c for c, _ in LANGS]))
    .replace("__LOCALES__", json.dumps(LOCALES))
    .replace("__UI_ASSIGN__", ui_assign)
    .replace("__CAT_ASSIGN__", cat_assign)
    .replace("__GUIDE_ASSIGN__", guide_assign_js)
    .replace("__TOOL_CALLS__", "\n".join(tool_calls))
    .replace("__DESC_ASSIGN__", json.dumps(desc_assign, ensure_ascii=False))
    .replace("__GUIDE_ASSIGN2__", json.dumps(guide_assign, ensure_ascii=False))
    .replace("__TITLE_ASSIGN__", json.dumps(title_assign, ensure_ascii=False)))

must("\nrenderGuides();\napplyLanguage(\"en\");",
     "\n" + js_block + "\nrenderGuides();\napplyLanguage(\"en\");")

SRC.write_text(s, encoding="utf-8")
print(f"upgraded {SRC}: tools {OLD_N}->{NEW_N}, bytes {len(s)}")

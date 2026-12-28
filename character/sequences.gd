extends RefCounted
const A=[[0.,"idle"],[.85,"listening"],[3.45,"thinking"],[6.15,"speaking",2],[9.38,"success"],[10.9,"end"]]
const B=[[0.,"idle"],[.75,"power"],[5.69,"working"],[6.86,"call"],[13.1,"down"],[17.18,"end"]]
const C=[[0.,"idle"],[.35,"power"],[.98,"interrupt"],[2.22,"idle"],[2.88,"power"],[4.33,"down"],[5.28,"power"],[7.77,"interrupt"],[9.33,"idle"],[10.,"power"],[13.73,"lock"],[17.54,"unlock"],[18.12,"power"],[22.24,"down"],[23.92,"interrupt"],[25.91,"idle"],[26.56,"end"]]
const D=[[0.,"idle"],[.72,"listening"],[2.65,"returning"],[3.23,"thinking"],[5.25,"speaking",0],[7.82,"success"],[9.,"working"],[10.7,"error"],[12.83,"hot"],[14.7,"lock"],[16.57,"unlock"],[16.84,"sleeping"],[18.45,"waking"],[20.7,"idle"],[21.42,"power"],[26.37,"open"],[27.61,"listening"],[29.49,"thinking"],[31.8,"speaking",3],[34.63,"success"],[36.11,"error"],[38.56,"working"],[39.4,"close"],[41.18,"down"],[45.,"end"]]
const STAGE=[[0.,"idle"],[.34,"power"],[3.39,"call"],[6.89,"close"],[7.9,"down"],[10.08,"end"]]
const QA=[[0.,"idle"],[.3,"listening"],[1.2,"thinking"],[2.22,"speaking",2],[2.99,"interrupt"],[3.77,"idle"],[4.26,"success"],[5.42,"working"],[5.94,"error"],[6.68,"hot"],[7.45,"lock"],[8.05,"unlock"],[8.34,"sleeping"],[9.02,"waking"],[10.97,"idle"],[11.5,"power"],[14.34,"call"],[17.84,"close"],[18.62,"down"],[20.74,"end"]]
const NORMAL=[[0.,"idle"],[.72,"listening"],[2.65,"returning"],[3.23,"thinking"],[5.25,"speaking",0],[7.82,"success"],[9.,"working"],[10.7,"error"],[12.83,"hot"],[14.7,"lock"],[16.57,"unlock"],[16.84,"sleeping"],[18.45,"waking"],[20.7,"idle"],[21.52,"end"]]
const STILL=[[0.,"idle"],[.28,"open_still"],[.83,"sealed_still"],[1.34,"end"]]
const CYCLES=[[0.,"sealed_still"],[.65,"open"],[2.6,"close"],[4.5,"call"],[10.91,"open"],[12.47,"close"],[14.35,"end"]]
const ARMS=[[0.,"open_still"],[.72,"listening"],[2.83,"thinking"],[5.12,"speaking",0],[7.82,"success"],[9.,"working"],[10.7,"error"],[13.12,"idle"],[13.81,"end"]]
const SHOWS=[A,B,C,D,STAGE,QA,NORMAL,STILL,CYCLES,ARMS]
const LABELS=["Conversation","Power Mode","Recovery","All states","Mechanics","Review","Normal","Fit","Helmet","Gauntlets"]
const MARKS={"listen":[.30,.583],"return":[1.20,.367],"chin":[1.57,.45],"speak":[2.22,.70],"interruption":[2.99,.583],"salute":[4.26,.99],"work":[5.42,.41],"error":[5.94,.52],"heat":[6.68,.50],"lock":[7.45,.44],"sleep":[8.34,.64],"wake":[9.02,1.18],"tap":[11.5,.65],"ignite":[12.14,.20],"deploy":[12.34,1.02],"helmet":[13.36,.58],"call":[14.34,.66],"reply":[15.,1.67],"close":[17.84,.64],"down":[18.62,1.65]}

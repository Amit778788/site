let p=0;
let m=0;
let w=0;

function counter(id,target,speed){

let value=0;

let x=setInterval(()=>{

value++;

document.getElementById(id).innerHTML=value;

if(value>=target){

clearInterval(x);

}

},speed);

}

counter("players",1450,2);

counter("matches",560,5);

counter("winners",420,6);

const cards=document.querySelectorAll(".card");

cards.forEach(card=>{

card.addEventListener("mouseenter",()=>{

card.style.transform="scale(1.05)";

});

card.addEventListener("mouseleave",()=>{

card.style.transform="scale(1)";

});

});

document.querySelectorAll("button").forEach(btn=>{

btn.addEventListener("click",()=>{

alert("Tournament Registration Coming Soon");

});

});
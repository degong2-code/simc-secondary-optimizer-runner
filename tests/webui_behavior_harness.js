"use strict";
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const nodes = new Map(), storage = new Map();
function element(tag="div") {
  const classes = new Set(), selectors = new Map();
  return {
    tagName:tag.toUpperCase(), children:[],
    // The VM has no layout engine. Model DOM relationships and selectors;
    // geometry/visibility is validated independently in real Chromium.
    get className(){return [...classes].join(" ");},
    set className(value){classes.clear();for(const x of String(value).split(/\s+/))if(x)classes.add(x);},
    contains(other){for(let n=other;n;n=n.parentNode)if(n===this)return true;return false;},
    matches(selector){
      const parts=/^([A-Za-z][\w-]*)?(?:\.([\w-]+))?$/.exec(selector);
      return Boolean(parts&&(!parts[1]||parts[1].toUpperCase()===this.tagName)&&
        (!parts[2]||classes.has(parts[2])));
    },
    getClientRects(){return [];},
    getBoundingClientRect(){return {top:0,bottom:0,left:0,right:0,width:0,height:0,x:0,y:0};},
    get childElementCount(){return this.children.filter(c=>c&&typeof c==="object"&&c.tagName).length;},
    get firstChild(){return this.children[0]??null;},
    get lastChild(){return this.children[this.children.length-1]??null;},
    get value(){return this._value??"";},
    set value(value){this._value=String(value);},
    hidden:false,
    disabled:false, checked:false, style:{setProperty(k,v){this[k]=String(v);}}, dataset:{},
    // Match DOM readback for the split numeric/source and icon/text displays.
    get textContent(){return (this._text??"")+this.children.map(c=>typeof c==="string"?c:(c?.textContent??"")).join("");},
    set textContent(value){this._text=String(value);this.children=[];this.options=[];},
    get selectedOptions(){return this.options.filter(o=>o.value===this.value);},
    options:[], listeners:{},
    append(...items){
      for(const item of items)if(item&&typeof item==="object"&&item.parentNode)item.remove();
      this.children.push(...items);
      for(const item of items)if(item&&typeof item==="object")item.parentNode=this;
      for(const item of items){
        if(item?.tagName==="OPTION")this.options.push(item);
        if(item?.tagName==="OPTGROUP")this.options.push(...item.options);
      }
    },
    appendChild(item){this.append(item);return item;},
    prepend(...items){
      for(const item of items)if(item&&typeof item==="object"&&item.parentNode)item.remove();
      this.children.unshift(...items);
      for(const item of items)if(item&&typeof item==="object")item.parentNode=this;
    },
    before(...items){
      const parent=this.parentNode;if(!parent)return;
      for(const item of items)if(item&&typeof item==="object"&&item.parentNode)item.remove();
      const index=parent.children.indexOf(this);if(index<0)return;
      parent.children.splice(index,0,...items);
      for(const item of items)if(item&&typeof item==="object")item.parentNode=parent;
    },
    after(...items){
      const parent=this.parentNode;if(!parent)return;
      for(const item of items)if(item&&typeof item==="object"&&item.parentNode)item.remove();
      const index=parent.children.indexOf(this);if(index<0)return;
      parent.children.splice(index+1,0,...items);
      for(const item of items)if(item&&typeof item==="object")item.parentNode=parent;
    },
    remove(){
      if(this.parentNode){
        this.parentNode.children=this.parentNode.children.filter(x=>x!==this);
        this.parentNode.options=this.parentNode.options.filter(x=>x!==this);
      }
    },
    replaceChildren(...items){this._text="";this.children=[];this.options=[];this.append(...items);},
    querySelector(key){
      // Lab88 moves the real direct-child heading into a new header. Model
      // this DOM relation, not a detached synthetic selector placeholder.
      if(key===":scope > label")return this.children.find(c=>c?.tagName==="LABEL")??null;
      if(key===".lab88-module-state"){
        const search=n=>{for(const c of n.children??[]){if(c?.matches?.(key))return c;const found=c&&typeof c==="object"?search(c):null;if(found)return found;}return null;};
        return search(this);
      }
      if(!selectors.has(key))selectors.set(key,element());return selectors.get(key);
    },
    querySelectorAll(){return [];},
    addEventListener(name,fn){(this.listeners[name]??=[]).push(fn);},
    setAttribute(key,value){(this.attributes??={})[key]=String(value);},
    getAttribute(key){return this.attributes?.[key]??null;},
    removeAttribute(key){if(this.attributes)delete this.attributes[key];},focus(){this.focused=true;document.activeElement=this;},select(){this.selected=true;},
    scrollIntoView(){this.scrolled=true;},
    get validity(){return {valid:this.checkValidity()};},
    checkValidity(){return true;},reportValidity(){return true;},
    classList:{toggle(name,on){if(on)classes.add(name);else classes.delete(name);},
      contains(name){return classes.has(name);},add(name){classes.add(name);},
      remove(name){classes.delete(name);}}
  };
}
const node = id => {if(!nodes.has(id))nodes.set(id,element());return nodes.get(id);};
// Model actual HTML input/select defaults, not empty fake divs.
// Read the page attributes so a changed declaration is visible to the tests.
const html=fs.readFileSync(require("node:path").join(require("node:path").dirname(process.argv[2]),"index.html"),"utf8");
const variationTag=html.match(/<input\b[^>]*\bid="combat-variation"[^>]*>/);
if(variationTag){
  node("combat-variation").tagName="INPUT";
  node("combat-variation").value=variationTag[0].match(/\bvalue="([^"]*)"/)?.[1]??"";
}
for(const id of ["combat-fixed-time","execution-report-mode","execution-profileset-size","execution-search-method"]){
  const selectTag=html.match(new RegExp('<select\\b[^>]*\\bid="'+id+'"[^>]*>([\\s\\S]*?)<\\/select>'));
  if(!selectTag)continue;
  const select=node(id);
  select.tagName="SELECT";
  select.disabled=/\bdisabled\b/.test(selectTag[0].split(">")[0]);
  const options=[...selectTag[1].matchAll(/<option\b[^>]*>/g)];
  for(const match of options){
    const option=element("option");
    option.value=match[0].match(/\bvalue="([^"]*)"/)?.[1]??"";
    select.append(option);
  }
  const selected=options.find(m=>/\bselected\b/.test(m[0]))??options[0];
  select.value=selected?.[0].match(/\bvalue="([^"]*)"/)?.[1]??"";
}
const document = {
  body:element("body"),activeElement:null,getElementById:node, querySelector:()=>null, querySelectorAll:()=>[], createElement:element,
  createTextNode:text=>({textContent:String(text)}),
  addEventListener(name,fn){assert.equal(name,"DOMContentLoaded");assert.equal(typeof fn,"function");}
};
const localStorage = {
  getItem:key=>storage.get(key)??null,
  setItem:(key,value)=>storage.set(key,String(value)),
  removeItem:key=>storage.delete(key)
};
const window = {confirm:()=>false,scrollTo(){},setInterval:()=>1,clearInterval(){}};
const navigator={clipboard:{writeText:async()=>{throw Error("UNEXPECTED_CLIPBOARD");}}};
const context = vm.createContext({document,window,localStorage,navigator,console,
  fetch:async()=>{throw Error("UNEXPECTED_NETWORK");},
  assert,node,storage,URLSearchParams,setTimeout,clearTimeout,setInterval,clearInterval});
(async()=>{
  vm.runInContext(fs.readFileSync(process.argv[2],"utf8"),context,{filename:"app.js"});
  // Native dialog geometry and buttons are exercised in the actual Chrome tests.
  // VM tests keep the existing injected consent decision boundary.
  vm.runInContext("requestCalculationConsent118=async ({title,notes=[]}={})=>window.confirm([title,...notes].join(' '))",context);
  vm.runInContext(fs.readFileSync(require("node:path").join(__dirname,"webui_behavior_fixtures.js"),"utf8"),
    context,{filename:"behavior-fixtures.js"});
  // stdin avoids Windows CreateProcess command-line limits for real catalog fixtures.
  const script=process.argv[3]??fs.readFileSync(0,"utf8");
  await vm.runInContext("(async()=>{\n"+script+"\n})()",context,
    {filename:"behavior-test.js"});
})().catch(err=>{console.error(err);process.exitCode=1;});

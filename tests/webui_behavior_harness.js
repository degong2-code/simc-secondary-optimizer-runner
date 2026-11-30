"use strict";
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const nodes = new Map(), storage = new Map();
function element(tag="div") {
  const classes = new Set(), selectors = new Map();
  return {
    tagName:tag.toUpperCase(), children:[], value:"", hidden:false,
    disabled:false, checked:false, style:{}, dataset:{}, textContent:"",
    options:[], listeners:{},
    append(...items){this.children.push(...items);},
    appendChild(item){this.append(item);return item;},
    replaceChildren(...items){this.children=[...items];this.options=[...items];},
    querySelector(key){if(!selectors.has(key))selectors.set(key,element());return selectors.get(key);},
    querySelectorAll(){return [];},
    addEventListener(name,fn){(this.listeners[name]??=[]).push(fn);},
    setAttribute(){},removeAttribute(){},focus(){this.focused=true;},
    checkValidity(){return true;},reportValidity(){return true;},
    classList:{toggle(name,on){if(on)classes.add(name);else classes.delete(name);},
      contains(name){return classes.has(name);},add(name){classes.add(name);},
      remove(name){classes.delete(name);}}
  };
}
const node = id => {if(!nodes.has(id))nodes.set(id,element());return nodes.get(id);};
const document = {
  getElementById:node, querySelectorAll:()=>[], createElement:element,
  createTextNode:text=>({textContent:String(text)}),
  addEventListener(name,fn){assert.equal(name,"DOMContentLoaded");assert.equal(typeof fn,"function");}
};
const localStorage = {
  getItem:key=>storage.get(key)??null,
  setItem:(key,value)=>storage.set(key,String(value)),
  removeItem:key=>storage.delete(key)
};
const window = {confirm:()=>false,scrollTo(){}};
const context = vm.createContext({document,window,localStorage,console,
  assert,node,storage,setTimeout,clearTimeout,setInterval,clearInterval});
(async()=>{
  vm.runInContext(fs.readFileSync(process.argv[2],"utf8"),context,{filename:"app.js"});
  await vm.runInContext("(async()=>{\n"+process.argv[3]+"\n})()",context,
    {filename:"behavior-test.js"});
})().catch(err=>{console.error(err);process.exitCode=1;});

import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const parts=source.match(/<script>([\s\S]*?)<\/script>/);
assert(parts,'HTML must contain original inline monitor code');
const script=parts[1];
const line=(name)=>{
 const start=script.split('\n').find(x=>x.startsWith(`const ${name}=`));
 assert(start,`missing ${name}`);return start;
};
const section=(start,end)=>{
 const a=script.indexOf(start),b=script.indexOf(end,a+1);assert(a>=0&&b>a,`${start} missing`);
 return script.slice(a,b);
};
const code=[
 line('pad'),line('todayLocal'),line('validDate'),line('timeMins'),
 section('function parseSeats(','function markChanged('),
 section('function todaySchedule(','function examProblems(')
].join('\n');
const ctx={state:{exams:[]},Date,Number,Math,String,Set,RegExp,Array};
vm.createContext(ctx);
vm.runInContext(code,ctx);
function evalExpression(js){return vm.runInContext(js,ctx)}
test('absence seat guard respects actual class size',()=>{
 assert.equal(evalExpression(`parseSeats('25',24).error.includes('超出應到人數')`),true);
 assert.equal(evalExpression(`parseSeats('3、3',24).error.includes('重複')`),true);
 assert.equal(evalExpression(`parseSeats('3、8、12',24).nums.length`),3);
 assert.equal(evalExpression(`attendance({expected:24,seats:'3、8',actual:null}).actual`),22);
});
test('schedule chooses active, upcoming, and finished correctly',()=>{
 ctx.state.exams=[
  {date:'2026-12-12',period:1,start:'09:00',end:'09:50'},
  {date:'2026-12-12',period:2,start:'10:00',end:'10:40'}
 ];
 assert.equal(evalExpression(`automaticPhase(new Date('2026-12-12T09:20:00')).index`),0);
 assert.equal(evalExpression(`automaticPhase(new Date('2026-12-12T09:55:00')).phase`),'upcoming');
 assert.equal(evalExpression(`automaticPhase(new Date('2026-12-12T10:20:00')).index`),1);
 assert.equal(evalExpression(`automaticPhase(new Date('2026-12-12T10:45:00')).phase`),'finished');
});
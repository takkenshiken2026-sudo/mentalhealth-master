# -*- coding: utf-8 -*-
"""問題ページ（過去問・実践演習・一問一答）で、その場で答えられるようにする部品。

静的な問題ページは、選択肢がただの文字で、答えを確かめるには「正答・解説を表示」を開くしかなかった。
ここでは JavaScript で選択肢をタップできるようにし、タップした答えの正誤・正答を示して解説を開く。

- HTML の本文（問題・選択肢・解説）は変えない。JavaScript が無い環境では従来どおり読むだけのページになる
- 4択は <ol class="q-opts" data-answer="3">、一問一答は <div class="q-mb-choices" data-answer="○" hidden> を置く
- 正答が無い問題（出題無効など）は data-answer を付けないので、タップできない
- 答えは端末に保存しない（学習記録は「過去問を解く」画面が受け持つ）
"""

from __future__ import annotations

import html


def opts_answer_attr(correct: object) -> str:
    """4択の <ol> に付ける data-answer 属性。正答が 1〜9 の番号でなければ空文字。"""
    s = str(correct if correct is not None else "").strip()
    if len(s) == 1 and s.isdigit() and s != "0":
        return f' data-answer="{s}"'
    return ""


def marubatsu_mount_html(answer_label: str) -> str:
    """一問一答の ○・× ボタンを差し込む場所（JavaScript が有効なときだけ表示）。"""
    if answer_label not in ("○", "×"):
        return ""
    return f'<div class="q-mb-choices" data-answer="{html.escape(answer_label, quote=True)}" hidden></div>'


_JS = r"""
(function(){
  var main=document.querySelector('.q-static-main');if(!main)return;
  var acc=main.querySelector('.q-answer-acc');
  var ol=main.querySelector('ol.q-opts[data-answer]');
  var mb=main.querySelector('.q-mb-choices[data-answer]');
  var box=ol||mb;if(!box||!acc)return;
  var ans=box.getAttribute('data-answer'),items=[];
  if(ol){items=[].slice.call(ol.querySelectorAll('li.q-opt'));}
  else{mb.hidden=false;['○','×'].forEach(function(s){var b=document.createElement('button');b.type='button';b.className='q-mb-btn';b.textContent=s;b.setAttribute('data-v',s);mb.appendChild(b);items.push(b);});}
  if(!items.length)return;
  var hint=document.createElement('p');hint.className='q-try-hint';
  hint.textContent=ol?'選択肢をタップすると、正誤と解説が表示されます。':'○か×をタップすると、正誤と解説が表示されます。';
  box.parentNode.insertBefore(hint,box);
  var res=document.createElement('div');res.className='q-try-result';res.setAttribute('role','status');res.hidden=true;
  box.parentNode.insertBefore(res,box.nextSibling);
  var done=false;
  function val(el,i){return ol?String(i+1):el.getAttribute('data-v');}
  function reset(){done=false;box.classList.remove('is-answered');res.hidden=true;res.textContent='';acc.open=false;
    items.forEach(function(x){x.classList.remove('is-answer','is-correct','is-wrong');x.removeAttribute('aria-disabled');});
    (items[0].focus&&items[0].focus());}
  function pick(el,i){
    if(done)return;done=true;box.classList.add('is-answered');
    var ok=val(el,i)===ans;
    items.forEach(function(x,j){if(val(x,j)===ans)x.classList.add('is-answer');x.setAttribute('aria-disabled','true');});
    el.classList.add(ok?'is-correct':'is-wrong');
    res.className='q-try-result '+(ok?'is-correct':'is-wrong');res.textContent='';
    var m=document.createElement('span');m.className='q-try-msg';
    m.textContent=ok?'正解です':'不正解です。正答は'+(ol?'（'+ans+'）':ans)+'です';
    var a=document.createElement('button');a.type='button';a.className='q-try-again';a.textContent='もう一度解く';a.onclick=reset;
    res.appendChild(m);res.appendChild(a);res.hidden=false;
    acc.open=true;
    try{res.scrollIntoView({block:'nearest',behavior:'smooth'});}catch(_e){}
    try{if(typeof window.gtag==='function')window.gtag('event','q_static_answer',{result:ok?'correct':'wrong',kind:ol?'choice':'marubatsu'});}catch(_e){}
  }
  items.forEach(function(el,i){
    el.classList.add('q-try-choice');
    if(ol){el.setAttribute('role','button');el.tabIndex=0;
      el.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();pick(el,i);}});}
    el.addEventListener('click',function(){pick(el,i);});
  });
})();
""".strip()

ANSWER_SCRIPT_HTML = "<script>" + " ".join(line.strip() for line in _JS.splitlines()) + "</script>"

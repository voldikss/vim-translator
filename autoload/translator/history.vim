" ============================================================================
" FileName: history.vim
" Author: voldikss <dyzplus@gmail.com>
" GitHub: https://github.com/voldikss
" ============================================================================

let s:data_dir = has('nvim') ? stdpath('data') : expand('~/.vim')
let s:history_dir = s:data_dir . '/vim-translator'
let s:history_db = get(g:, 'translator_history_db', s:history_dir . '/translation_history.sqlite3')
let s:history_script = expand('<sfile>:p:h') . '/../../script/history.py'

function! s:python_executable() abort
  if exists('g:python3_host_prog') && executable(g:python3_host_prog)
    return g:python3_host_prog
  elseif executable('python3')
    return 'python3'
  elseif executable('python')
    return 'python'
  endif
  return ''
endfunction

function! s:run(operation, payload) abort
  let python = s:python_executable()
  if empty(python)
    call translator#util#show_msg('Python is required for translation history', 'error')
    return v:null
  endif

  let command = shellescape(python) . ' ' . shellescape(s:history_script)
        \ . ' ' . shellescape(a:operation) . ' ' . shellescape(s:history_db)
  let output = system(command, json_encode(a:payload))
  if v:shell_error != 0
    call translator#util#show_msg('Unable to access translation history database', 'error')
    return v:null
  endif
  try
    return json_decode(output)
  catch
    call translator#util#show_msg('Invalid response from history database helper', 'error')
    return v:null
  endtry
endfunction

function! s:padding_end(text, length) abort
  let text = a:text
  let len = len(text)
  if len < a:length
    for i in range(a:length-len)
      let text .= ' '
    endfor
  endif
  return text
endfunction

function! translator#history#save(translations) abort
  if !g:translator_history_enable
    return
  endif
  call s:run('save', {'translations': a:translations})
endfunction

function! translator#history#export() abort
  let rows = s:run('export', {})
  if type(rows) != v:t_list
    return
  endif
  if empty(rows)
    call translator#util#show_msg('History is empty', 'warning')
    return
  endif

  tabnew
  setlocal buftype=nofile bufhidden=wipe noswapfile
  call setline(1, map(rows, 's:padding_end(v:val[0], 25) . v:val[1]'))
  setlocal filetype=translator_history
  syn match TranslateHistoryQuery #\v^.*\v%25v#
  syn match TranslateHistoryTrans #\v%26v.*$#
  hi def link TranslateHistoryQuery Keyword
  hi def link TranslateHistoryTrans String
endfunction

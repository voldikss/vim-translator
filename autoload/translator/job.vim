" ============================================================================
" FileName: job.vim
" Author: voldikss <dyzplus@gmail.com>
" GitHub: https://github.com/voldikss
" ============================================================================

if has('nvim')
  function! s:on_stdout_nvim(type, jobid, data, event) abort
    call s:start(a:type, a:data, a:event)
  endfunction

  function! s:on_exit_nvim(jobid, code, event) abort
    call s:on_exit(a:code)
  endfunction
else
  function! s:on_stdout_vim(type, event, ch, msg) abort
    call s:start(a:type, a:msg, a:event)
  endfunction

  function! s:on_exit_vim(ch, code) abort
    call s:on_exit(a:code)
  endfunction
endif

let s:active_jobs = 0

function! s:on_exit(code) abort
  let s:active_jobs = max([0, s:active_jobs - 1])
  let g:translator_status = s:active_jobs > 0 ? 'translating' : ''
  if a:code != 0
    call translator#util#show_msg('Translation process exited with code ' . a:code, 'error')
  endif
endfunction

function! translator#job#jobstart(cmd, type) abort
  let s:active_jobs += 1
  let g:translator_status = 'translating'
  let s:stdout_save = {}
  if has('nvim')
    let callback = {
          \ 'on_stdout': function('s:on_stdout_nvim', [a:type]),
          \ 'on_stderr': function('s:on_stdout_nvim', [a:type]),
          \ 'on_exit': function('s:on_exit_nvim')
          \ }
    let job = jobstart(a:cmd, callback)
    let failed = job <= 0
  else
    let callback = {
          \ 'out_cb': function('s:on_stdout_vim', [a:type, 'stdout']),
          \ 'err_cb': function('s:on_stdout_vim', [a:type, 'stderr']),
          \ 'exit_cb': function('s:on_exit_vim'),
          \ 'out_io': 'pipe',
          \ 'err_io': 'pipe',
          \ 'in_io': 'null',
          \ 'out_mode': 'nl',
          \ 'err_mode': 'nl',
          \ 'timeout': '2000'
          \ }
    let job = job_start(join(map(copy(a:cmd), 'shellescape(v:val)'), ' '), callback)
    let failed = job_status(job) ==# 'fail'
  endif
  if failed
    let s:active_jobs -= 1
    let g:translator_status = s:active_jobs > 0 ? 'translating' : ''
    call translator#util#show_msg('Failed to start translation process', 'error')
  endif
endfunction

function! s:start(type, data, event) abort
  " Nvim returns a list; Vim returns a string.
  if type(a:data) == v:t_list
    let message = join(a:data, "\n")
  else
    let message = a:data
  endif

  if translator#util#safe_trim(message) ==# '' | return | endif
  call translator#logger#log(message)

  if a:event ==# 'stdout'
    try
      let translations = json_decode(message)
    catch
      call translator#util#show_msg('Invalid translation response: ' . v:exception, 'error')
      return
    endtry
    if type(translations) != v:t_dict || !get(translations, 'status', 0) || empty(get(translations, 'results', []))
      call translator#util#show_msg('Translation failed', 'error')
      return
    endif

    let s:stdout_save = translations
    if a:type ==# 'echo'
      call translator#action#echo(translations)
    elseif a:type ==# 'window'
      call translator#action#window(translations)
    else
      call translator#action#replace(translations)
    endif
    call translator#history#save(translations)
  elseif a:event ==# 'stderr'
    call translator#util#show_msg(message, 'error')
    if !empty(s:stdout_save) && a:type ==# 'echo'
      call translator#action#echo(s:stdout_save)
    endif
  endif
endfunction

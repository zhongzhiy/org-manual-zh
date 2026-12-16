;;; build_manual.el --- Export Org manual to Texinfo with CJK emphasis support -*- lexical-binding: t; -*-

(setq gc-cons-threshold (* 50 1000 1000))
(setq eval-expression-print-level 4
      print-level 4
      print-length 10
      debug-on-error nil)

(require 'org)
(require 'ox-texinfo)

(setq org-confirm-babel-evaluate nil)
(setq org-id-track-globally nil)

;; Override `org-element--parse-generic-emphasis' from Org 9.8.7 (Emacs 31.1)
;; to allow CJK fullwidth punctuation adjacent to emphasis markers (* / _ + ~ =).
;; Arbitrary CJK letters are intentionally excluded to avoid false positives on / or _.
(defun org-element--parse-generic-emphasis (mark type)
  "Parse emphasis object at point, if any.

MARK is the delimiter string used.  TYPE is a symbol among
`bold', `code', `italic', `strike-through', `underline', and
`verbatim'.

Assume point is at first MARK."
  (save-excursion
    (let ((origin (point)))
      (unless (bolp) (forward-char -1))
      (let ((opening-re
             (rx-to-string
              `(seq (or line-start
                        (any space ?- ?\( ?' ?\" ?\{
                             ?\u3001 ?\u3002 ?\uff0c ?\uff1a ?\uff1b ?\uff01 ?\uff1f
                             ?\uff08 ?\uff09 ?\u3010 ?\u3011 ?\u300a ?\u300b ?\u300c ?\u300d ?\u300e ?\u300f ?\u201c ?\u201d ?\u2018 ?\u2019 ?\u2014))
                    ,mark
                    (not space)))))
        (when (looking-at-p opening-re)
          (goto-char (1+ origin))
          (let ((closing-re
                 (rx-to-string
                  `(seq
                    (not space)
                    (group ,mark)
                    (or (any space ?- ?. ?, ?\; ?: ?! ?? ?' ?\" ?\) ?\} ?\\ ?\[
                             ?\u3001 ?\u3002 ?\uff0c ?\uff1a ?\uff1b ?\uff01 ?\uff1f
                             ?\uff08 ?\uff09 ?\u3010 ?\u3011 ?\u300a ?\u300b ?\u300c ?\u300d ?\u300e ?\u300f ?\u201c ?\u201d ?\u2018 ?\u2019 ?\u2014)
                        line-end)))))
            (when (re-search-forward closing-re nil t)
              (let ((closing (match-end 1)))
                (goto-char closing)
                (let* ((post-blank (skip-chars-forward " \t"))
                       (contents-begin (1+ origin))
                       (contents-end (1- closing)))
                  (org-element-create
                   type
                   (append
                    (list :begin origin
                          :end (point)
                          :post-blank post-blank)
                    (if (memq type '(code verbatim))
                        (list :value
                              (and (memq type '(code verbatim))
                                   (org-element-deferred-create
                                    t #'org-element--substring
                                    (- contents-begin origin)
                                    (- contents-end origin))))
                      (list :contents-begin contents-begin
                            :contents-end contents-end)))))))))))))

(let* ((args command-line-args-left)
       (input-file (expand-file-name (or (car args) "doc/org-manual.org")))
       (output-file (when (cadr args) (expand-file-name (cadr args)))))
  (setq command-line-args-left nil)
  (find-file input-file)
  (if output-file
      (org-export-to-file 'texinfo output-file)
    (org-texinfo-export-to-texinfo)))

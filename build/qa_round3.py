# QA round 3 fixes (found by Claude's exploratory pass), applied after qa_round2.py.

# QA3-01 Check-in: sensible length limits; very long unbroken text can no longer push the page wider than the screen.
R('data-k="${k}" data-pi="${i}" data-pf="t"', 'maxlength="600" data-k="${k}" data-pi="${i}" data-pf="t"')
R('data-pf="n"', 'maxlength="40" data-pf="n"')
R('id="i-title"', 'id="i-title" maxlength="120"')
R('<textarea id="i-ask"', '<textarea id="i-ask" maxlength="2000"')
R(".md ul,.md ol{margin:4px 0 8px}", ".md ul,.md ol{margin:4px 0 8px}.card,.card p,.card li,.card td,.card summary,.card h3,.card b{overflow-wrap:anywhere}")

# QA3-02 Goals: title up to 80 characters, unit up to 12; numbers within a trillion.
R('id="gT"', 'id="gT" maxlength="80"')
R('id="gU"', 'id="gU" maxlength="12"')
R("if(+s===+g)return fieldErr('#gG','The target should be different from where you are now.');",
  "if(+s===+g)return fieldErr('#gG','The target should be different from where you are now.');if(Math.abs(+s)>1e12)return fieldErr('#gS','That number looks too large. Check it.');if(Math.abs(+g)>1e12)return fieldErr('#gG','That number looks too large. Check it.');")

# QA3-03 Exchange link: a bare address gets https:// added; anything that is not a web address is refused with a message
# (before, such links were silently dropped after "Posted.").
R('id="xLink"', 'id="xLink" maxlength="300"')
R('id="xAuth"', 'id="xAuth" maxlength="80"')
R('id="xCat"', 'id="xCat" maxlength="60"')
R("if($('#xDet').value.trim().length>2000)return fieldErr('#xDet','Keep the details under 2,000 characters.');",
  "if($('#xDet').value.trim().length>2000)return fieldErr('#xDet','Keep the details under 2,000 characters.');{let lk=$('#xLink').value.trim();if(lk&&!/^[a-z][a-z0-9+.-]*:/i.test(lk))lk='https://'+lk.replace(/^\\/+/,'');if(/^http:\\/\\//i.test(lk))lk='https://'+lk.slice(7);if(lk&&!/^https:\\/\\/[a-z0-9-]+(\\.[a-z0-9-]+)+([\\/?#][^\\s]*)?$/i.test(lk))return fieldErr('#xLink','Use a web address, like https://example.com.');$('#xLink').value=lk}")

# QA3-04 Names and contact fields: sensible limits.
s = s.replace('<input id="pName" value=', '<input id="pName" maxlength="60" value=')   # two copies (join form and profile)
R('id="iNm"', 'id="iNm" maxlength="60"')
R('id="pCo"', 'id="pCo" maxlength="80"')
R('id="pPh"', 'id="pPh" maxlength="20"')

# QA3-05 Venue: cost and deposit within Rs 10 crore; deposit not negative.
R('id="vVen"', 'id="vVen" maxlength="120"')
R("return fieldErr('#vCost','Cost cannot be negative.');",
  "return fieldErr('#vCost','Cost cannot be negative.');if(+$('#vCost').value>1e8)return fieldErr('#vCost','That cost looks too large. Check it.');if($('#vDep').value!==''&&(+$('#vDep').value<0||+$('#vDep').value>1e8||isNaN(+$('#vDep').value)))return fieldErr('#vDep','Check the deposit amount.');")

# QA3-06 Fund: amounts in rupees and paise only (at most 2 decimals).
R('id="lNote"', 'id="lNote" maxlength="200"')
R("if(amt>10000000)return fieldErr('#lAmt','That amount looks too large. Check it.');",
  "if(amt>10000000)return fieldErr('#lAmt','That amount looks too large. Check it.');if(!/^\\d+(\\.\\d{1,2})?$/.test(String($('#lAmt').value).trim()))return fieldErr('#lAmt','Use at most 2 decimal places (paise).');")

# QA3-07 Events: title, place and details limits.
R('<input id="eT"', '<input id="eT" maxlength="120"')
R('<input id="eP"', '<input id="eP" maxlength="200"')
R('<textarea id="eDt"', '<textarea id="eDt" maxlength="2000"')

# Round 4 fixes live in their own file.
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa_round4.py'), encoding='utf-8').read())

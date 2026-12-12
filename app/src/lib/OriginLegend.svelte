<script lang="ts">
  import { t } from "./i18n.svelte";
  import Prov from "./Prov.svelte";
</script>

<details class="small muted" data-testid="origin-legend">
  <summary>{t("How to read the origin labels")}</summary>
  <ul class="plain">
    <li><Prov origin={{ method: "rule" }} title="" /> {t("Made by code of this project; no language model.")}</li>
    <li><Prov origin={{ method: "model", detail: "id" }} title="" /> {t("Written by the named language model.")}</li>
    <li><Prov origin={{ method: "api" }} title="" /> {t("Compared with the official law.go.kr API.")}</li>
    <li><Prov origin={{ method: "browser" }} title="" /> {t("Worked out on this page, not part of the data.")}</li>
    <li><Prov origin={{ method: "unknown" }} title="" /> {t("The data does not record it.")}</li>
  </ul>
  <p>{t("Press a label to see every recorded step behind the item.")}</p>
</details>

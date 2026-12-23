<script setup>
import { colr } from '../lib/viz.js'
const props = defineProps({
  name: String,
  value: Number,
  suffix: { type: String, default: '' },
  width: { type: Number, default: 88 },
  // true면 만족도 색상(colr)을 쓰지 않음 — 언급 비중처럼 감성과 무관한 값에 씀
  neutral: { type: Boolean, default: false },
})
</script>

<template>
  <div class="arow">
    <span class="nm" :style="{ width: width + 'px' }">{{ name }}</span>
    <span class="tr"><i :style="{ width: Math.max(value, 3) + '%', background: props.neutral ? '#6b8bd6' : colr(value) }"></i></span>
    <span class="sc">{{ value }}{{ suffix }}</span>
  </div>
</template>

<style scoped>
@media(max-width:540px){
  .nm{width:64px !important;font-size:13px}
}
</style>

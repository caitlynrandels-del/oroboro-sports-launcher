from oroboro_loop import *
knowledge={}
exec('def Loop(input, knowledge):\n context=process_previous_knowledge(knowledge, heuristics=True, specifics="on_demand", truncate=True)\n output=process(input, context)\n knowledge=update_knowledge(previous=knowledge, new=output, preserve_heuristics=True, retain_specifics=True)\n return output, knowledge')
exec('while True:\n input=observe()\n output, knowledge=Loop(input, knowledge)')

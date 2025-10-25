package main

import (
	"fmt"
	"log"
	"net/http"
	"sync"
)

var (
	servico2EstaFalhando = true
	lock                 = sync.RWMutex{}
)

func handlerSaudavel(w http.ResponseWriter, r *http.Request) {
	log.Println("[Go Serv 1 - :8081] Recebeu request. Respondendo 200 OK.")
	fmt.Fprint(w, "Hello World 1 (Saudável)")
}

func handlerInstavel(w http.ResponseWriter, r *http.Request) {
	lock.RLock()
	estaFalhando := servico2EstaFalhando
	lock.RUnlock()

	if estaFalhando {
		log.Println("[Go Serv 2 - :8082] Recebeu request. Estou falhando! Respondendo 500 ❌")
		http.Error(w, "Erro interno simulado no Serviço 2", http.StatusInternalServerError)
	} else {
		log.Println("[Go Serv 2 - :8082] Recebeu request. Estou bem! Respondendo 200 OK ✅")
		fmt.Fprint(w, "Hello World 2 (Recuperado)")
	}
}

func handlerToggle(w http.ResponseWriter, r *http.Request) {
	lock.Lock()
	servico2EstaFalhando = !servico2EstaFalhando
	lock.Unlock()

	status := "agora está SAUDÁVEL."
	if servico2EstaFalhando {
		status = "agora está FALHANDO."
	}
	log.Printf("[Go Serv 2 - :8082] /toggle chamado. Serviço 2 %s", status)
	fmt.Fprintf(w, "Serviço 2 %s", status)
}

func main() {
	mux1 := http.NewServeMux()
	mux1.HandleFunc("/", handlerSaudavel)

	log.Println("Subindo Serviço 1 (Saudável) em http://localhost:8081")
	go func() {
		if err := http.ListenAndServe(":8081", mux1); err != nil {
			log.Fatal("Serviço 1 falhou: ", err)
		}
	}()

	mux2 := http.NewServeMux()
	mux2.HandleFunc("/", handlerInstavel)
	mux2.HandleFunc("/toggle", handlerToggle)

	log.Println("Subindo Serviço 2 (Instável) em http://localhost:8082")
	log.Println("--> Serviço 2 COMEÇA FALHANDO (retornando HTTP 500).")
	log.Println("--> Acesse http://localhost:8082/toggle para recuperá-lo.")

	if err := http.ListenAndServe(":8082", mux2); err != nil {
		log.Fatal("Serviço 2 falhou: ", err)
	}
}

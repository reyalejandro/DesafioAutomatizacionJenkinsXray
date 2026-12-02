pipeline {
  agent any
  parameters {
    string(name: 'tag', description: 'tag para ejecución de escenario o plan de pruebas')
  }
  tools {
    gradle 'gradle-7.6'
  }
  stages {
    stage('EjecucionPruebasRetornoReportTesting') {
      stages {
        stage('git') {
          steps {
            git branch: 'main', url: 'https://github.com/reyalejandro/DesafioAutomatizacionJenkinsXray'
          }
        }
        stage('gradle') {
          steps {
            sh 'gradle --v'
            // Más tarde: "$tag" entre comillas para que una expresión con espacios llegue entera a Gradle
            sh 'gradle runWithCucumber -P tags="$tag"'
          }
        }
        stage('Xray Gherkin Documentation Export') {
          steps {
            // Más tarde: el mismo script que se corre a mano (curl -f, jq, sin -k); antes estaba copiado acá
            sh 'bash loadReport.sh'

          }
        }
      }
    }
  }
}
